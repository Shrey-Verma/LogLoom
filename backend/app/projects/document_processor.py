import io

import PyPDF2
from fastapi import UploadFile


class DocumentProcessor:
    """Handles processing of various document types for project context."""

    @staticmethod
    async def process_pdf(file: UploadFile) -> dict[str, str]:
        """Process a PDF file and extract its text content.

        Args:
            file: The uploaded PDF file

        Returns:
            A dictionary containing the extracted text content by page number

        """
        content = {}
        try:
            pdf_content = await file.read()
            pdf_file = io.BytesIO(pdf_content)

            pdf_reader = PyPDF2.PdfReader(pdf_file)

            for i, page in enumerate(pdf_reader.pages, 1):
                text = page.extract_text()
                if text.strip():
                    content[f"page_{i}"] = text.strip()

            return content
        except Exception as e:
            raise ValueError(f"Error processing PDF: {e!s}") from e
        finally:
            await file.close()

    @staticmethod
    def validate_pdf_size(file_size: int, max_size_mb: int = 10) -> bool:
        """Validate if the PDF file size is within acceptable limits.

        Args:
            file_size: Size of the file in bytes
            max_size_mb: Maximum allowed size in megabytes

        Returns:
            bool: True if file size is acceptable, False otherwise

        """
        max_size_bytes = max_size_mb * 1024 * 1024
        return file_size <= max_size_bytes
