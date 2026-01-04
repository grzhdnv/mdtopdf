import os
import shutil
import re
import pypandoc
from weasyprint import HTML, CSS


def fix_metadata_error(file_path):
    """
    Replaces '---' with '***' if it appears later in the file
    to prevent Pandoc from misidentifying it as YAML metadata.
    """
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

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
    return [CSS(filename=path) for path in css_paths]


def html_to_pdf(html_file, pdf_file, css_paths=None):
    print(f"Generating PDF: {pdf_file}...")
    pdf_generator = HTML(html_file)
    stylesheets = []
    if css_paths:
        stylesheets = apply_styles(pdf_generator, css_paths)

    pdf_generator.write_pdf(pdf_file, stylesheets=stylesheets)


def combine_and_convert(input_directory):
    # Setup paths
    input_directory = os.path.abspath(input_directory)
    dir_name = os.path.basename(input_directory)
    output_directory = f"./out/{dir_name}"

    if not os.path.exists(input_directory):
        print(f"Error: Directory '{input_directory}' not found.")
        return

    if not os.path.exists(output_directory):
        os.makedirs(output_directory)
        print(f"Created output directory: {output_directory}")

    # Locate CSS files (assuming they are in the script's directory)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    styles_css = os.path.join(script_dir, "styles.css")
    kindle_css = os.path.join(script_dir, "kindle_styles.css")

    # 1. Collect and Prepare Markdown Files
    print(f"Scanning {input_directory}...")
    md_files = sorted(
        [f for f in os.listdir(input_directory) if f.endswith("_g3translated.md")]
    )

    if not md_files:
        print("No such files found.")
        return

    processed_files = []
    for filename in md_files:
        src = os.path.join(input_directory, filename)
        dst = os.path.join(output_directory, filename)
        shutil.copy2(src, dst)
        fix_metadata_error(dst)
        processed_files.append(dst)

        # 2. Convert Combined Markdown to Single HTML
        # Pandoc accepts a list of files and concatenates them automatically.
        combined_html_path = os.path.join(output_directory, "Combined_Document.html")
        # Using the specific title requested by the user
        document_title = "Dorival (2016)"

        print(f"Converting {len(processed_files)} files to HTML...")
        try:
            pypandoc.convert_file(
                processed_files,
                "html5",
                outputfile=combined_html_path,
                extra_args=[
                    "-s",
                    "--self-contained",
                    "--toc",
                    f"--metadata=title:{document_title}",
                ],
            )
            print(f"Created combined HTML: {combined_html_path}")
        except RuntimeError as e:
            print(f"Pandoc conversion failed: {e}")
            return

    # 3. Generate Academic PDF
    # Inject Academic Styles
    change_style(combined_html_path, styles_css)
    academic_pdf_path = os.path.join(
        output_directory, f"{dir_name}_Combined_Academic.pdf"
    )
    html_to_pdf(combined_html_path, academic_pdf_path, css_paths=[styles_css])
    print(f"Success! {academic_pdf_path}")

    # 4. Generate Kindle PDF
    # Inject Kindle Styles (overwriting the previous style tag)
    change_style(combined_html_path, kindle_css)
    kindle_pdf_path = os.path.join(output_directory, f"{dir_name}_Combined_Kindle.pdf")
    html_to_pdf(combined_html_path, kindle_pdf_path, css_paths=[kindle_css])
    print(f"Success! {kindle_pdf_path}")


if __name__ == "__main__":
    input_path = "../academic_reader/bio/Dorival_2006"

    combine_and_convert(input_path)
