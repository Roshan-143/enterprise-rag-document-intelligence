
import json
import pymupdf
from pathlib import Path


# Get project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Define directories
INPUT_DIR = BASE_DIR / "data" / "raw"
OUTPUT_DIR = BASE_DIR / "data" / "processed" / "extracted"
OCR_DIR = BASE_DIR / "data" / "processed" / "ocr_pages"

# Create output directories
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
OCR_DIR.mkdir(parents=True, exist_ok=True)


def parse_pdf(pdf_path):
    """Extract text and metadata from each PDF page."""

    pdf_path = Path(pdf_path)

    output_file = OUTPUT_DIR / f"{pdf_path.stem}.jsonl"
    ocr_document_dir = OCR_DIR / pdf_path.stem

    ocr_document_dir.mkdir(parents=True, exist_ok=True)

    total_pages = 0
    text_pages = 0
    image_pages = 0
    ocr_pages = 0

    try:
        with pymupdf.open(pdf_path) as doc:

            with output_file.open("w", encoding="utf-8") as file:

                for page_index, page in enumerate(doc):

                    # 1. Extract selectable text
                    extracted_text = page.get_text("text").strip()

                    # 2. Detect embedded images
                    images = page.get_images(full=True)
                    image_count = len(images)

                    # 3. Basic scanned-page detection
                    needs_ocr = (
                        len(extracted_text) < 50
                        and image_count > 0
                    )

                    total_pages += 1

                    if extracted_text:
                        text_pages += 1

                    if image_count > 0:
                        image_pages += 1

                    # 4. Render pages that may need OCR
                    if needs_ocr:
                        ocr_pages += 1

                        pix = page.get_pixmap(
                            dpi=150,
                            alpha=False
                        )

                        image_path = (
                            ocr_document_dir /
                            f"page_{page_index + 1:04d}.png"
                        )

                        pix.save(str(image_path))

                    # 5. Store page information
                    page_data = {
                        "document_name": pdf_path.name,
                        "page_number": page_index + 1,
                        "text": extracted_text,
                        "character_count": len(extracted_text),
                        "image_count": image_count,
                        "needs_ocr": needs_ocr
                    }

                    # 6. Save one JSON record per page
                    file.write(
                        json.dumps(
                            page_data,
                            ensure_ascii=False
                        ) + "\n"
                    )

        # Display summary
        print("\n========== PDF SUMMARY ==========")
        print(f"Document: {pdf_path.name}")
        print(f"Total pages: {total_pages}")
        print(f"Pages containing text: {text_pages}")
        print(f"Pages containing images: {image_pages}")
        print(f"Pages flagged for OCR: {ocr_pages}")
        print(f"JSON output: {output_file}")
        print("=================================")

    except Exception as error:
        print(f"Error processing {pdf_path.name}: {error}")


def process_all_pdfs():

    pdf_files = list(INPUT_DIR.rglob("*.pdf"))

    if not pdf_files:
        print("No PDF files found!")
        return

    print(f"Found {len(pdf_files)} PDF files.")

    for pdf_file in pdf_files:
        parse_pdf(pdf_file)


if __name__ == "__main__":

    # Test only the healthcare PDF initially
    medical_pdf = (
        INPUT_DIR /
        "healthcare" /
        "cdsco_medical_device_alert.pdf"
    )

    if medical_pdf.exists():
        parse_pdf(medical_pdf)
    else:
        print(f"PDF not found: {medical_pdf}")
