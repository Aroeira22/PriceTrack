# core/backends.py
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from django.db.models import Q

UserModel = get_user_model()

class EmailBackend(ModelBackend):
    """
    Backend de autenticação customizado.

    Permite que os usuários façam login usando seu endereço de e-mail.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Sobrescreve o método authenticate para permitir login com e-mail.
        O parâmetro 'username' na verdade conterá o e-mail vindo do formulário.
        """
        print(f"--- Tentando autenticar com EmailBackend ---")
        print(f"E-mail recebido: {username}")
        
        try:
            # Tenta encontrar um usuário que tenha o e-mail fornecido (insensível a maiúsculas/minúsculas).
            user = UserModel.objects.get(email__iexact=username)
            print(f"Usuário encontrado no banco de dados: {user.username}")
            
            # Se o usuário for encontrado, verifica se a senha está correta.
            if user.check_password(password):
                print(">>> Senha CORRETA. Autenticação bem-sucedida.")
                return user # Retorna o objeto do usuário em caso de sucesso
            else:
                print(">>> Senha INCORRETA. Autenticação falhou.")
                return None

        except UserModel.DoesNotExist:
            print(">>> Nenhum usuário encontrado com este e-mail.")
            return None

    def get_user(self, user_id):
        """
        Sobrescreve o método get_user para obter um usuário pelo seu ID.
        """
        try:
            return UserModel.objects.get(pk=user_id)
        except UserModel.DoesNotExist:
            return None

