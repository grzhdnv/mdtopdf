import os
import sys
from pypdf import PdfWriter

# Hardcoded suffixes as requested
SUFFIXES = ["g3translated_Academic.pdf", "g3translated_Kindle.pdf"]


def combine_pdfs(directory_path):
    """
    Scans the directory for PDF files matching specific suffixes.
    Combines them into single PDF files per suffix, ordered by filename.
    """
    directory_path = os.path.abspath(directory_path)
    if not os.path.exists(directory_path):
        print(f"Error: Directory '{directory_path}' does not exist.")
        return

    print(f"Scanning {directory_path} for PDFs to combine...")

    for suffix in SUFFIXES:
        # 1. Find matching files
        pdf_files = [
            f
            for f in os.listdir(directory_path)
            if f.endswith(suffix) and not f.startswith("Combined_")
        ]

        if not pdf_files:
            print(f"No files found for suffix '{suffix}'. Skipping.")
            continue

        # 2. Sort by filename
        pdf_files.sort()
        print(f"\nFound {len(pdf_files)} files for suffix '{suffix}':")
        for f in pdf_files:
            print(f" - {f}")

        # 3. Merge
        merger = PdfWriter()
        try:
            for filename in pdf_files:
                file_path = os.path.join(directory_path, filename)
                merger.append(file_path)

            # 4. Write output
            output_filename = f"Combined{suffix}"
            output_path = os.path.join(directory_path, output_filename)

            merger.write(output_path)
            merger.close()

            print(f"Successfully created: {output_path}")

        except Exception as e:
            print(f"Failed to merge files for suffix '{suffix}': {e}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
    else:
        input_path = "./out/Dorival_2006"

    combine_pdfs(input_path)
