#!/usr/bin/env python3

import argparse
import sys
import os
from pdf_parser import parse_table2_to_csv


def main():
    """
    Simple CLI to extract Table 2 from mutual fund PDF statements to CSV.
    """
    print("Mutual Fund Helper - Table 2 Extractor")
    
    # Set up argument parser
    parser = argparse.ArgumentParser(
        description="Extract Table 2 from mutual fund PDF statements to CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --pdf statement.pdf
  python main.py --pdf statement.pdf --password mypassword
        """
    )
    
    parser.add_argument(
        '--pdf',
        required=True,
        help='Path to the input PDF file'
    )
    
    parser.add_argument(
        '--password',
        help='Password for password-protected PDF files'
    )
    
    # Parse arguments
    args = parser.parse_args()
    
    # Validate input file exists
    if not os.path.exists(args.pdf):
        print(f"Error: PDF file not found: {args.pdf}")
        sys.exit(1)
    
    # Validate input file has .pdf extension
    if not args.pdf.lower().endswith('.pdf'):
        print(f"Error: Input file must be a PDF: {args.pdf}")
        sys.exit(1)
    
    try:
        # Extract Table 2 to CSV
        print(f"Extracting Table 2 from: {args.pdf}")
        output_file = parse_table2_to_csv(args.pdf, args.password)
        print(f"✓ Success! Table 2 saved to: {output_file}")
        
    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()