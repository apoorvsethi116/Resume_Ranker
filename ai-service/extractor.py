# ai-service/extractor.py
import PyPDF2
import requests
import io

def extract_text_from_url(pdf_url: str) -> str:
    """Downloads a PDF from a URL and extracts the raw text."""
    try:
        # Download the PDF from Cloudinary
        response = requests.get(pdf_url)
        response.raise_for_status() # Check for download errors

        # Read the PDF from the downloaded bytes
        reader = PyPDF2.PdfReader(io.BytesIO(response.content))
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + "\n"
        
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF from URL: {e}")
        return ""