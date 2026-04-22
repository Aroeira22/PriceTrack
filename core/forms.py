# core/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from .models import PriceAlert

class CustomUserCreationForm(UserCreationForm):
    """
    Um formulário de criação de usuário customizado que inclui o campo de e-mail
    e ajusta o campo de usuário para ser o nome da pessoa.
    """
    email = forms.EmailField(
        required=True,
        label="E-mail",
        help_text='Obrigatório. Usaremos este e-mail para o login e para enviar os alertas de preço.'
    )
    
    # Este campo será usado para capturar o nome completo, mas não será o username final.
    full_name = forms.CharField(
        max_length=150,
        required=True,
        label="Nome Completo",
        help_text='Obrigatório. Máximo de 150 caracteres.'
    )

    class Meta(UserCreationForm.Meta):
        model = User
        # A ordem dos campos no formulário. Note que 'username' não está mais aqui.
        fields = ('full_name', 'email')

    def save(self, commit=True):
        """
        Sobrescreve o método save para criar um username a partir do e-mail
        e salvar o nome completo no campo first_name.
        """
        user = super().save(commit=False)
        # O username será a parte do e-mail antes do @
        user.username = self.cleaned_data['email'].split('@')[0]
        user.first_name = self.cleaned_data['full_name']
        
        if commit:
            user.save()
        return user


class EmailAuthenticationForm(AuthenticationForm):
    """
    Formulário de autenticação customizado para fazer login com e-mail em vez de nome de usuário.
    """
    # Sobrescreve o campo 'username' para aceitar e validar um e-mail.
    username = forms.EmailField(
        label="E-mail",
        widget=forms.EmailInput(attrs={'autofocus': True})
    )


class PriceAlertForm(forms.ModelForm):
    # Adicionamos a URL como um campo do formulário, mas não do modelo
    product_url = forms.URLField(label='URL do Produto', max_length=500)

    class Meta:
        model = PriceAlert
        # O formulário irá lidar diretamente apenas com estes campos do modelo
        fields = ['min_price', 'max_price']
        labels = {
            'min_price': 'Preço Mínimo (R$)',
            'max_price': 'Preço Máximo (R$)',
        }

