import pytest

from app.services.cv_service import CVService


def test_validate_pdf_accepts_pdf_file():
    CVService.validate_pdf(
        filename="candidate.pdf",
        content_type="application/pdf",
        file_size=1024,
    )


@pytest.mark.parametrize(
    ("filename", "content_type", "file_size", "error"),
    [
        (None, "application/pdf", 1024, "FileName"),
        ("candidate.txt", "application/pdf", 1024, "Only PDF"),
        ("candidate.pdf", "text/plain", 1024, "File Type"),
        ("candidate.pdf", "application/pdf", 0, "Empty"),
        ("candidate.pdf", "application/pdf", CVService.MAX_FILE_SIZE + 1, "10MB"),
    ],
)
def test_validate_pdf_rejects_invalid_files(
    filename, content_type, file_size, error
):
    with pytest.raises(ValueError, match=error):
        CVService.validate_pdf(
            filename=filename,
            content_type=content_type,
            file_size=file_size,
        )
