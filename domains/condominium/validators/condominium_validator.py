from pathlib import Path

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from shared.validators import validate_cnpj

ALLOWED_DOCUMENT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
ALLOWED_DOCUMENT_FORMATS = {"JPEG", "PNG", "BMP"}
MAX_DOCUMENT_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_DOCUMENT_DIMENSION = 512


class CondominiumValidator:
    @staticmethod
    def validate_cnpj(cnpj):
        if not validate_cnpj(cnpj):
            raise ValueError("CNPJ inválido.")


def validate_document_extension(file):
    """Valida a extensão permitida para o documento do condomínio."""
    if not file:
        return

    extension = Path(file.name).suffix.lower()
    if extension not in ALLOWED_DOCUMENT_EXTENSIONS:
        raise ValidationError(
            "Formato de arquivo inválido. São permitidos apenas arquivos "
            ".jpg, .jpeg, .png e .bmp."
        )


def validate_document_size(file):
    """Limita o documento do condomínio a 10 MB."""
    if not file:
        return

    if file.size > MAX_DOCUMENT_SIZE:
        raise ValidationError(
            "O arquivo não pode ultrapassar 10 MB."
        )


def validate_document_dimensions(file):
    """Limita as dimensões da imagem a 512x512 pixels."""
    if not file:
        return

    position = None
    try:
        position = file.tell()
        file.seek(0)
    except (AttributeError, OSError, ValueError):
        pass

    try:
        with Image.open(file) as image:
            if image.format not in ALLOWED_DOCUMENT_FORMATS:
                raise ValidationError(
                    "Formato de imagem inválido. Utilize apenas .jpg, "
                    ".jpeg, .png ou .bmp."
                )
            width, height = image.size
    except ValidationError:
        raise
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ):
        raise ValidationError(
            "O arquivo enviado não é uma imagem válida."
        )
    finally:
        if position is not None:
            try:
                file.seek(position)
            except (AttributeError, OSError, ValueError):
                pass

    if width > MAX_DOCUMENT_DIMENSION or height > MAX_DOCUMENT_DIMENSION:
        raise ValidationError(
            "As dimensões da imagem não podem ultrapassar 512x512 pixels."
        )
