import os
import re
import sys
import shutil
import pypandoc
from weasyprint import HTML, CSS


def fix_metadata_error(file_path):
    """
    Replaces '---' with '***' if it appears later in the file
    to prevent Pandoc from misidentifying it as YAML metadata.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # We only keep the first occurrence of --- (if it's at line 1)
    # Everything else becomes a horizontal rule ***
    fixed_lines = []
    for i, line in enumerate(lines):
        if line.strip() == "---" and i > 0:
            fixed_lines.append("***\n")
        else:
            fixed_lines.append(line)

    with open(file_path, "w", encoding="utf-8") as f:
        f.writelines(fixed_lines)


def change_style(html_file, css_file):
    """
    Replaces the content of <style> tags in the HTML file with the content of the provided CSS file.
    """
    try:
        with open(css_file, "r", encoding="utf-8") as f:
            css_content = f.read()

        with open(html_file, "r", encoding="utf-8") as f:
            html_content = f.read()

        if "<style>" in html_content:
            new_content = re.sub(
                r"<style>.*?</style>",
                f"<style>\n{css_content}\n</style>",
                html_content,
                flags=re.DOTALL,
            )
        else:
            new_content = html_content.replace(
                "</head>", f"<style>\n{css_content}\n</style>\n</head>"
            )

        with open(html_file, "w", encoding="utf-8") as f:
            f.write(new_content)
        print(f"Style updated in {html_file} using {css_file}")

    except Exception as e:
        print(f"Failed to update style: {e}")


def apply_styles(pdf_generator, css_paths):
    """
    Accepts PDF generator object (WeasyPrint HTML instance) and list of CSS file paths.
    Returns a list of CSS objects for use in PDF generation.
    """
    return [CSS(filename=path) for path in css_paths]


def md_to_html(input_md, output_html, default_css="styles.css"):
    if not os.path.exists(input_md):
        print(f"Error: {input_md} not found.")
        return

    # Step 1: Fix the YAML/Horizontal rule issue
    fix_metadata_error(input_md)

    # Step 2: Convert to HTML
    try:
        pypandoc.convert_file(
            input_md,
            "html5",
            outputfile=output_html,
            extra_args=[
                "-s",
                "--self-contained",
                "--metadata",
                "title=Hélène de Montgeroult (Dorival, 2016)",
                "--toc",
            ],
        )
        # Apply the default styles.css to the generated HTML
        change_style(output_html, default_css)
        print(f"Success! {output_html} has been created.")
    except RuntimeError as e:
        print(f"Conversion failed: {e}")


def html_to_pdf(html_file, pdf_file, css_paths=None):
    """
    Converts HTML to PDF, optionally applying external CSS files.
    """
    pdf_generator = HTML(html_file)
    stylesheets = []
    if css_paths:
        stylesheets = apply_styles(pdf_generator, css_paths)

    pdf_generator.write_pdf(pdf_file, stylesheets=stylesheets)


def process_directory(input_directory):
    """
    Scans the directory for .md files, creates an output directory,
    copies files there, and processes each one to generate:
    1. HTML (with default academic styles)
    2. Academic PDF
    3. Kindle PDF
    """
    # Normalize path
    input_directory = os.path.abspath(input_directory)

    # Check if input directory exists
    if not os.path.exists(input_directory):
        print(f"Error: Input directory '{input_directory}' does not exist.")
        return

    # Create output directory
    output_directory = f"./out/{os.path.basename(input_directory)}"
    if not os.path.exists(output_directory):
        os.makedirs(output_directory)
        print(f"Created output directory: {output_directory}")
    else:
        print(f"Using existing output directory: {output_directory}")

    # Determine paths to CSS files (assuming they are in the same dir as this script)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    styles_css = os.path.join(script_dir, "styles.css")
    kindle_css = os.path.join(script_dir, "kindle_styles.css")

    # Check if CSS files exist
    if not os.path.exists(styles_css):
        print(f"Warning: {styles_css} not found.")
    if not os.path.exists(kindle_css):
        print(f"Warning: {kindle_css} not found.")

    print(f"Processing Markdown files in: {input_directory}")

    for filename in os.listdir(input_directory):
        if filename.endswith("_g3translated.md"):
            # Original file path
            original_md = os.path.join(input_directory, filename)

            # Destination paths in output directory
            # We work on a copy to avoid modifying the original with fix_metadata_error
            working_md = os.path.join(output_directory, filename)

            # Copy file
            shutil.copy2(original_md, working_md)

            base_name = os.path.splitext(filename)[0]
            output_html = os.path.join(output_directory, f"{base_name}.html")
            academic_pdf = os.path.join(output_directory, f"{base_name}_Academic.pdf")
            kindle_pdf = os.path.join(output_directory, f"{base_name}_Kindle.pdf")

            print(f"\n--- Processing {filename} ---")

            # 1. Generate base HTML from the COPY
            # (includes fixing metadata and applying default academic styles)
            md_to_html(working_md, output_html, default_css=styles_css)

            # 2. Generate Academic PDF
            # The HTML already has styles.css embedded, but passing it ensures consistency
            html_to_pdf(output_html, academic_pdf, css_paths=[styles_css])
            print(f"Generated {academic_pdf}")

            # 3. Generate Kindle PDF
            # We replace the embedded style with kindle styles to ensure no conflict
            change_style(output_html, kindle_css)
            html_to_pdf(output_html, kindle_pdf, css_paths=[kindle_css])
            print(f"Generated {kindle_pdf}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        input_path = sys.argv[1]
    else:
        # Default to current directory if no argument provided
        input_path = "../academic_reader/bio/Dorival_2006/missed"

    process_directory(input_path)
