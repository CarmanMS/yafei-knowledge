import fitz

def extract_text(pdf_path):
    doc = fitz.open(pdf_path)
    text = ""
    for page in doc:
        text += page.get_text()
    return text

if __name__ == "__main__":
    pdf_path = r"c:\Users\wucha\Desktop\ai\Lee_JungJin.pdf"
    content = extract_text(pdf_path)
    with open(r"c:\Users\wucha\Desktop\ai\lee_jungjin_content.txt", "w", encoding="utf-8") as f:
        f.write(content)
