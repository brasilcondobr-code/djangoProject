from io import BytesIO

import pytest
from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from domains.condominium.forms import CondominiumFormAdmin


def _image_file(name="documento.png", size=(100, 100), image_format="PNG"):
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format=image_format)
    content_type = {
        "PNG": "image/png",
        "JPEG": "image/jpeg",
        "BMP": "image/bmp",
    }[image_format]
    return SimpleUploadedFile(
        name, buffer.getvalue(), content_type=content_type
    )


def _form_data(
    address,
    type_condominium,
    structure,
    code="COND010",
    cnpj="11.222.333/0001-81",
):
    return {
        "code": code,
        "name": "Condomínio Formulário",
        "cnpj": cnpj,
        "state_registration": "123",
        "municipal_registration": "456",
        "type_condominium": type_condominium.pk,
        "struction_condominium": structure.pk,
        "address": address.pk,
        "is_active": "on",
    }


def _form(address, type_condominium, structure, files=None, **overrides):
    data = _form_data(address, type_condominium, structure)
    data.update(overrides)
    return CondominiumFormAdmin(data=data, files=files)


@pytest.mark.django_db
class TestCondominiumFormFile:

    def test_file_field_is_required_single_image_input(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(_condo_address, _condo_type, _condo_structure)
        field = form.fields["file"]

        assert field.required is True
        assert isinstance(field.widget, forms.ClearableFileInput)
        assert field.widget.attrs["accept"] == ".jpg,.jpeg,.png,.bmp"
        assert "multiple" not in field.widget.attrs
        assert "512x512" in str(field.help_text)
        assert "10 MB" in str(field.help_text)

    @pytest.mark.parametrize(
        "name,image_format",
        [
            ("documento.jpg", "JPEG"),
            ("documento.jpeg", "JPEG"),
            ("documento.png", "PNG"),
            ("documento.bmp", "BMP"),
        ],
    )
    def test_accepts_allowed_formats(
        self,
        _condo_address,
        _condo_type,
        _condo_structure,
        name,
        image_format,
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={"file": _image_file(name, image_format=image_format)},
        )

        assert form.is_valid(), form.errors

    def test_rejects_missing_file(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(_condo_address, _condo_type, _condo_structure)

        assert not form.is_valid()
        assert "file" in form.errors
        assert "obrigatório" in str(form.errors["file"])

    def test_rejects_disallowed_extension(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={
                "file": SimpleUploadedFile(
                    "documento.pdf",
                    _image_file().read(),
                    content_type="application/pdf",
                )
            },
        )

        assert not form.is_valid()
        assert "file" in form.errors
        assert ".jpg" in str(form.errors["file"])

    def test_rejects_invalid_image_content(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={
                "file": SimpleUploadedFile(
                    "documento.jpg", b"conteudo", content_type="image/jpeg"
                )
            },
        )

        assert not form.is_valid()
        assert "file" in form.errors
        assert "imagem válida" in str(form.errors["file"])

    def test_accepts_maximum_dimensions(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={"file": _image_file(size=(512, 512))},
        )

        assert form.is_valid(), form.errors

    def test_rejects_dimensions_above_limit(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={"file": _image_file(size=(513, 100))},
        )

        assert not form.is_valid()
        assert "file" in form.errors
        assert "512x512" in str(form.errors["file"])

    def test_rejects_file_above_10mb(
        self, _condo_address, _condo_type, _condo_structure
    ):
        content = _image_file().read() + b"0" * (10 * 1024 * 1024)
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={
                "file": SimpleUploadedFile(
                    "documento.png", content, content_type="image/png"
                )
            },
        )

        assert not form.is_valid()
        assert "file" in form.errors
        assert "10 MB" in str(form.errors["file"])

    def test_saves_file_under_administrative_documents(
        self, _condo_address, _condo_type, _condo_structure
    ):
        form = _form(
            _condo_address,
            _condo_type,
            _condo_structure,
            files={"file": _image_file()},
        )

        assert form.is_valid(), form.errors
        condominium = form.save()

        assert condominium.file.name.startswith(
            "administrative/documents/"
        )
