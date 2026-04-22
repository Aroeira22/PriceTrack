# core/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import PriceAlert, PriceCheck, Product
# Garanta que o formulário customizado está sendo importado corretamente
from .forms import PriceAlertForm, CustomUserCreationForm
from .scraper import obter_dados_do_produto

from django.db import IntegrityError
# --- Views de Acesso e Páginas Estáticas ---

def home(request):
    """Renderiza a página inicial (landing page)."""
    return render(request, 'home.html')

def registro(request):
    """Lida com o registro de novos usuários."""
    if request.method == 'POST':
        # Usa o nosso formulário customizado que pede o e-mail
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'Conta criada com sucesso para {username}! Você já pode fazer login.')
            return redirect('login')
    else:
        # Usa o nosso formulário customizado que pede o e-mail
        form = CustomUserCreationForm()
    return render(request, 'registro.html', {'form': form})

# --- View Principal do Painel ---

@login_required
def dashboard(request):
    """
    Exibe o painel do usuário e lida com a criação de novos alertas,
    usando a lógica de produto compartilhado.
    """
    if request.method == 'POST':
        form = PriceAlertForm(request.POST)
        if form.is_valid():
            url = form.cleaned_data.get('product_url')
            
            dados_produto = obter_dados_do_produto(url)
            
            if dados_produto['sucesso']:
                # Busca um produto com a URL; se não existir, cria um novo.
                produto, created = Product.objects.get_or_create(
                    product_url=url,
                    defaults={
                        'product_name': dados_produto['nome'],
                        'last_price': dados_produto['preco_atual']
                    }
                )

                # Se o produto já existia, apenas atualizamos seus dados
                if not created:
                    produto.product_name = dados_produto['nome']
                    produto.last_price = dados_produto['preco_atual']
                    produto.save()
                
                try:
                    # Tenta criar o alerta para o usuário e o produto
                    PriceAlert.objects.create(
                        user=request.user,
                        product=produto,
                        min_price=form.cleaned_data.get('min_price'),
                        max_price=form.cleaned_data.get('max_price'),
                    )
                    messages.success(request, 'Alerta criado e adicionado à sua lista!')
                except IntegrityError:
                    messages.warning(request, 'Você já possui um alerta ativo para este produto.')

            else:
                messages.error(request, f"Falha ao criar alerta: {dados_produto['erro']}")

            return redirect('dashboard')
    
    else:
        form = PriceAlertForm()

    # Usamos select_related para otimizar a busca dos dados do produto
    alerts = PriceAlert.objects.filter(user=request.user).order_by('-created_at').select_related('product')
    
    context = { 'form': form, 'alerts': alerts }
    return render(request, 'dashboard.html', context)

@login_required
def alert_detail(request, alert_id):
    """
    Exibe os detalhes e o HISTÓRICO COMPARTILHADO de um alerta.
    """
    alert = get_object_or_404(PriceAlert, id=alert_id, user=request.user)
    
    # A MUDANÇA PRINCIPAL: busca o histórico a partir do produto, não do alerta!
    history = alert.product.history.all() # Usando o related_name que definimos no modelo
    
    context = { 'alert': alert, 'history': history }
    return render(request, 'alert_detail.html', context)