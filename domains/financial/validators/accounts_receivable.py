from pathlib import Path

from django.core.exceptions import ValidationError

from domains.administrative.validators import validate_file_size_10mb

ALLOWED_ACCOUNTS_RECEIVABLE_FILE_EXTENSIONS = {
    ".doc",
    ".docx",
    ".pdf",
    ".odt",
    ".txt",
    ".rtf",
}


def validate_accounts_receivable_file_extension(file):
    """Valida as extensões aceitas para anexos de Contas a Receber."""
    if not file:
        raise ValidationError("O arquivo é obrigatório.")

    extension = Path(getattr(file, "name", "")).suffix.lower()

    if extension not in ALLOWED_ACCOUNTS_RECEIVABLE_FILE_EXTENSIONS:
        raise ValidationError(
            "Formato de arquivo inválido. São permitidos apenas "
            ".doc, .docx, .pdf, .odt, .txt e .rtf."
        )


def validate_accounts_receivable_file_size(file):
    """Limita os anexos de Contas a Receber a 10 MB."""
    validate_file_size_10mb(file)


def validate_accounts_receivable_files(files):
    """Valida extensão e tamanho de cada arquivo enviado."""
    errors = []
    for file in files:
        try:
            validate_accounts_receivable_file_extension(file)
            validate_accounts_receivable_file_size(file)
        except ValidationError as exc:
            errors.extend(exc.messages)
    if errors:
        raise ValidationError(errors)
