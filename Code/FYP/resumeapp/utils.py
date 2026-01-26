import chardet
import PyPDF2
from docx import Document

def extract_text_from_file(file):
    """
    Extracts text from TXT, PDF, and DOCX files, ensuring correct formatting.
    """
    file_extension = file.name.split('.')[-1].lower()
    print(f"Detected file extension: {file_extension}")  # Debugging

    # **TXT File Handling**
    if file_extension == 'txt':
        raw_data = file.read()
        detected_encoding = chardet.detect(raw_data)['encoding']
        return raw_data.decode(detected_encoding or 'utf-8')

    # **PDF File Handling**
    elif file_extension == 'pdf':
        text = ""
        try:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                extracted_text = page.extract_text()  # Extract text from page
                if extracted_text:
                    text += extracted_text + "\n"
        except Exception as e:
            return f"Error extracting PDF text: {str(e)}"
        return text.strip()

    # **DOCX File Handling (Properly Extract Bold, Italic, and Lists)**
    elif file_extension in ['doc', 'docx']:
        try:
            doc = Document(file)
            html_content = ""

            for para in doc.paragraphs:
                para_text = ""

                # **Iterate over runs to check formatting**
                for run in para.runs:
                    run_text = run.text
                    if run.bold:
                        run_text = f"<b>{run_text}</b>"
                    if run.italic:
                        run_text = f"<i>{run_text}</i>"
                    para_text += run_text

                # **Apply appropriate HTML tags**
                if para.style and para.style.name.startswith("Heading"):
                    html_content += f"<h2>{para_text}</h2>"
                elif para.style and "List" in para.style.name:
                    html_content += f"<li>{para_text}</li>"
                else:
                    html_content += f"<p>{para_text}</p>"

            return html_content

        except Exception as e:
            return f"Error extracting DOCX text: {str(e)}"

    return "Unsupported file type"
