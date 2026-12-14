from pathlib import Path

from django.core.exceptions import ValidationError

ALLOWED_ACCOUNTS_PAYABLE_FILE_EXTENSIONS = {
    ".doc",
    ".docx",
    ".pdf",
    ".odt",
    ".txt",
    ".rtf",
}


def validate_accounts_payable_file_extension(file):
    """Valida as extensões aceitas para anexos de Contas a Pagar."""
    if not file:
        raise ValidationError("O arquivo é obrigatório.")

    extension = Path(getattr(file, "name", "")).suffix.lower()

    if extension not in ALLOWED_ACCOUNTS_PAYABLE_FILE_EXTENSIONS:
        raise ValidationError(
            "Formato de arquivo inválido. São permitidos apenas "
            ".doc, .docx, .pdf, .odt, .txt e .rtf."
        )
