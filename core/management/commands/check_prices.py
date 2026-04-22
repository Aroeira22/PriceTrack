# core/management/commands/check_prices.py

import time
from django.core.management.base import BaseCommand
from django.conf import settings
from decimal import Decimal
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from core.scraper import obter_dados_do_produto
from core.models import PriceAlert, PriceCheck, Product # Importar Product

class Command(BaseCommand):
    help = 'Verifica os preços de produtos com alertas ativos e notifica usuários.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Iniciando a verificação de produtos...'))
        
        # 1. Pega todos os produtos que têm pelo menos um alerta ativo (sem duplicatas)
        produtos_para_checar = Product.objects.filter(pricealert__is_active=True).distinct()

        if not produtos_para_checar:
            self.stdout.write(self.style.WARNING('Nenhum produto com alerta ativo encontrado.'))
            return
            
        for produto in produtos_para_checar:
            self.stdout.write(f"\nVerificando produto: {produto.product_name or produto.product_url[:50]}")
            dados_produto = obter_dados_do_produto(produto.product_url)
            time.sleep(2)

            if not dados_produto.get('sucesso') or not dados_produto.get('preco_atual'):
                self.stdout.write(self.style.ERROR(f"  -> Falha ao buscar dados: {dados_produto.get('erro')}"))
                continue
                
            preco_atual_decimal = Decimal(str(dados_produto['preco_atual']))
            
            # 2. Salva a verificação no histórico do PRODUTO e atualiza seu último preço
            PriceCheck.objects.create(product=produto, price=preco_atual_decimal)
            produto.last_price = preco_atual_decimal
            produto.save(update_fields=['last_price'])
            self.stdout.write(f"  -> Preço atual encontrado: R$ {preco_atual_decimal}")

            # 3. Encontra TODOS os alertas ativos para este produto e notifica cada usuário
            for alerta in produto.pricealert_set.filter(is_active=True):
                self.stdout.write(f"  -> Comparando com o alerta do usuário: {alerta.user.username}")
                
                if alerta.min_price <= preco_atual_decimal <= alerta.max_price:
                    self.stdout.write(self.style.SUCCESS('  -> PREÇO DENTRO DA FAIXA! Enviando e-mail...'))
                    
                    melhor_preco_historico = produto.history.order_by('price').first()
                    info_melhor_preco_html = ""
                    if melhor_preco_historico:
                        data = melhor_preco_historico.checked_at.strftime("%d/%m/%Y")
                        info_melhor_preco_html = f'✨ Melhor preço já encontrado: <strong>R$ {melhor_preco_historico.price}</strong> em {data}'

                    context = {
                        'user_name': alerta.user.first_name or alerta.user.username,
                        'product_name': produto.product_name, 'current_price': preco_atual_decimal,
                        'min_price': alerta.min_price, 'max_price': alerta.max_price,
                        'product_url': produto.product_url, 'best_price_info': info_melhor_preco_html,
                    }
                    
                    html_content = render_to_string('alerta_email.html', context)
                    text_content = strip_tags(html_content)

                    try:
                        msg = EmailMultiAlternatives(
                            subject=f'Oportunidade: {produto.product_name} está na sua faixa de preço!',
                            body=text_content, from_email=settings.EMAIL_HOST_USER, to=[alerta.user.email]
                        )
                        msg.attach_alternative(html_content, "text/html")
                        msg.send()
                        
                        alerta.is_active = False
                        alerta.save(update_fields=['is_active'])
                        self.stdout.write(self.style.SUCCESS(f'  -> E-mail enviado para {alerta.user.email}'))
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f'  -> Erro ao enviar e-mail: {e}'))
                else:
                    self.stdout.write(self.style.NOTICE('  -> Preço fora da faixa.'))
                    
        self.stdout.write(self.style.SUCCESS('\nVerificação de produtos concluída.'))