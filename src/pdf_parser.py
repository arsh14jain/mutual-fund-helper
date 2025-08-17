import camelot
import pandas as pd
import re
import os
import tempfile
from pypdf import PdfReader, PdfWriter
from typing import Optional


def parse_table2_to_csv(pdf_path: str, password: Optional[str] = None) -> str:
    """
    Extract Table 2 (mutual fund holdings) from PDF and save as clean CSV.
    
    Args:
        pdf_path (str): Path to the input PDF file
        password (Optional[str]): Password for encrypted PDF files
    
    Returns:
        str: Path to the output CSV file
    """
    try:
        # Handle password-protected PDFs
        pdf_to_parse = decrypt_pdf(pdf_path, password) if password else pdf_path
        
        # Find Table 2 using multiple detection strategies
        tables = detect_tables(pdf_to_parse)
        
        if len(tables) < 2:
            raise ValueError(f"Table 2 not found in PDF file: {pdf_path}")
        
        # Extract and clean Table 2
        table2_df = tables[1].df  # Table 2 (0-based index 1)
        print(f"Extracting Table 2: {table2_df.shape[0]} rows, {table2_df.shape[1]} columns")
        
        cleaned_df = clean_mutual_fund_table(table2_df)
        
        # Save to CSV with descriptive filename
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_path = f"{base_name}_mutual_fund_holdings.csv"
        cleaned_df.to_csv(output_path, index=False)
        
        # Cleanup temporary file
        if password and pdf_to_parse != pdf_path:
            os.unlink(pdf_to_parse)
        
        return output_path
        
    except Exception as e:
        # Cleanup on error
        if password and 'pdf_to_parse' in locals() and pdf_to_parse != pdf_path:
            try:
                os.unlink(pdf_to_parse)
            except:
                pass
        raise Exception(f"Error parsing PDF: {str(e)}")


def detect_tables(pdf_path: str):
    """Try multiple strategies to detect tables in PDF."""
    strategies = [
        {'flavor': 'stream', 'params': {}},
        {'flavor': 'lattice', 'params': {}},
        {'flavor': 'stream', 'params': {'edge_tol': 500}},
        {'flavor': 'lattice', 'params': {'line_scale': 15}},
    ]
    
    for i, strategy in enumerate(strategies):
        try:
            print(f"Trying detection strategy {i+1}...")
            tables = camelot.read_pdf(pdf_path, flavor=strategy['flavor'], pages='all', **strategy['params'])
            print(f"Found {len(tables)} tables")
            
            if len(tables) >= 2 and tables[1].df.shape[0] > 5:
                print(f"Table 2 has {tables[1].df.shape[0]} rows, {tables[1].df.shape[1]} columns")
                return tables
                
        except Exception as e:
            print(f"Strategy {i+1} failed: {str(e)}")
            continue
    
    raise ValueError("Could not detect tables in PDF")


def clean_mutual_fund_table(df: pd.DataFrame) -> pd.DataFrame:
    """Clean mutual fund holdings table with proper headers and data filtering."""
    cleaned_df = df.copy()
    
    # Strip whitespace from all text
    for col in cleaned_df.columns:
        if cleaned_df[col].dtype == 'object':
            cleaned_df[col] = cleaned_df[col].astype(str).str.strip()
    
    # Find and set proper headers
    header_row_idx = find_header_row(cleaned_df)
    if header_row_idx is not None:
        cleaned_df = set_headers_and_remove_junk(cleaned_df, header_row_idx)
    
    # Remove empty rows
    cleaned_df = cleaned_df.dropna(how='all')
    cleaned_df = cleaned_df[~(cleaned_df.astype(str) == '').all(axis=1)]
    
    # Filter by Folio No. (primary key)
    cleaned_df = filter_by_folio_number(cleaned_df)
    
    # Convert numeric columns
    cleaned_df = convert_financial_columns(cleaned_df)
    
    print(f"Final mutual fund holdings: {len(cleaned_df)} rows, {len(cleaned_df.columns)} columns")
    print(f"Columns: {list(cleaned_df.columns)}")
    
    return cleaned_df.reset_index(drop=True)


def find_header_row(df: pd.DataFrame) -> Optional[int]:
    """Find the row containing mutual fund column headers."""
    header_keywords = ['folio', 'isin', 'scheme', 'cost', 'unit', 'nav', 'market', 'registrar', 'balance', 'value']
    
    for idx, row in df.iterrows():
        row_text = ' '.join(str(val).lower() for val in row if pd.notna(val) and str(val).strip())
        
        if any(keyword in row_text for keyword in header_keywords):
            meaningful_cols = sum(1 for val in row if pd.notna(val) and len(str(val).strip()) > 2)
            if meaningful_cols >= 5:
                print(f"Found header row at index {idx}")
                return idx
    
    print("No clear header row found")
    return None


def set_headers_and_remove_junk(df: pd.DataFrame, header_row_idx: int) -> pd.DataFrame:
    """Set column names from header row and remove junk rows."""
    new_headers = []
    for val in df.iloc[header_row_idx]:
        if pd.isna(val) or str(val).strip() == '':
            new_headers.append(f'Column_{len(new_headers)+1}')
        else:
            new_headers.append(str(val).strip())
    
    df.columns = new_headers
    df = df.iloc[header_row_idx + 1:].reset_index(drop=True)
    print(f"Removed {header_row_idx + 1} rows before data (including header)")
    
    return df


def filter_by_folio_number(df: pd.DataFrame) -> pd.DataFrame:
    """Remove rows with empty Folio No. (primary key)."""
    folio_col = None
    for col in df.columns:
        if 'folio' in str(col).lower():
            folio_col = col
            break
    
    if not folio_col:
        print("Warning: Folio No. column not found")
        return df
    
    before_count = len(df)
    df = df[
        df[folio_col].notna() & 
        (df[folio_col].astype(str).str.strip() != '') &
        (df[folio_col].astype(str).str.strip() != 'nan')
    ]
    after_count = len(df)
    print(f"Filtered out {before_count - after_count} rows with empty Folio No.")
    
    return df


def convert_financial_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convert financial columns to numeric format."""
    numeric_keywords = ['amount', 'balance', 'value', 'price', 'nav', 'cost']
    
    for col in df.columns:
        if any(keyword in str(col).lower() for keyword in numeric_keywords):
            df[col] = df[col].apply(clean_currency_value)
    
    return df


def clean_currency_value(value):
    """Clean and convert currency values to float."""
    if pd.isna(value) or value == '':
        return None
    
    str_value = str(value).strip()
    # Remove currency symbols and commas
    str_value = re.sub(r'[₹$€£¥,\s]', '', str_value)
    
    # Handle parentheses as negative
    if str_value.startswith('(') and str_value.endswith(')'):
        str_value = '-' + str_value[1:-1]
    
    try:
        return float(str_value)
    except ValueError:
        return str_value


def decrypt_pdf(pdf_path: str, password: str) -> str:
    """Decrypt password-protected PDF to temporary file."""
    try:
        reader = PdfReader(pdf_path)
        
        if reader.is_encrypted and not reader.decrypt(password):
            raise ValueError("Incorrect password for PDF file")
        
        temp_fd, temp_path = tempfile.mkstemp(suffix='.pdf')
        
        try:
            writer = PdfWriter()
            for page in reader.pages:
                writer.add_page(page)
            
            with os.fdopen(temp_fd, 'wb') as temp_file:
                writer.write(temp_file)
            
            return temp_path
            
        except Exception as e:
            os.unlink(temp_path)
            raise e
            
    except Exception as e:
        if "Incorrect password" in str(e):
            raise ValueError(f"Incorrect password for PDF file: {pdf_path}")
        else:
            raise Exception(f"Error processing password-protected PDF: {str(e)}")