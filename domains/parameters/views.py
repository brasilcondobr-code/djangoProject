from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from .models import DocumentType, InfractionsType
from .forms import DocumentTypeForm, InfractionsTypeForm


class ParameterAuditViewMixin:
    def form_valid(self, form):
        if form.instance.pk is None:
            form.instance.created_by = self.request.user
        form.instance.updated_by = self.request.user
        return super().form_valid(form)


class DocumentTypeListView(LoginRequiredMixin, ListView):
    model = DocumentType
    template_name = 'parameters/document_type/list.html'
    context_object_name = 'document_types'
    paginate_by = 20

class DocumentTypeCreateView(ParameterAuditViewMixin, LoginRequiredMixin, CreateView):
    model = DocumentType
    form_class = DocumentTypeForm
    template_name = 'parameters/document_type/form.html'
    success_url = reverse_lazy('document-type-list')

class DocumentTypeUpdateView(ParameterAuditViewMixin, LoginRequiredMixin, UpdateView):
    model = DocumentType
    form_class = DocumentTypeForm
    template_name = 'parameters/document_type/form.html'
    success_url = reverse_lazy('document-type-list')

class DocumentTypeDeleteView(LoginRequiredMixin, DeleteView):
    model = DocumentType
    template_name = 'parameters/document_type/confirm_delete.html'
    success_url = reverse_lazy('document-type-list')

class DocumentTypeDetailView(LoginRequiredMixin, DetailView):
    model = DocumentType
    template_name = 'parameters/document_type/detail.html'
    context_object_name = 'document_type'

class InfractionsTypeListView(LoginRequiredMixin, ListView):
    model = InfractionsType
    template_name = 'parameters/infractions_type/list.html'
    context_object_name = 'infractions_types'
    paginate_by = 20

class InfractionsTypeCreateView(ParameterAuditViewMixin, LoginRequiredMixin, CreateView):
    model = InfractionsType
    form_class = InfractionsTypeForm
    template_name = 'parameters/infractions_type/form.html'
    success_url = reverse_lazy('infractions-type-list')

class InfractionsTypeUpdateView(ParameterAuditViewMixin, LoginRequiredMixin, UpdateView):
    model = InfractionsType
    form_class = InfractionsTypeForm
    template_name = 'parameters/infractions_type/form.html'
    success_url = reverse_lazy('infractions-type-list')

class InfractionsTypeDeleteView(LoginRequiredMixin, DeleteView):
    model = InfractionsType
    template_name = 'parameters/infractions_type/confirm_delete.html'
    success_url = reverse_lazy('infractions-type-list')

class InfractionsTypeDetailView(LoginRequiredMixin, DetailView):
    model = InfractionsType
    template_name = 'parameters/infractions_type/detail.html'
    context_object_name = 'infractions_type'
