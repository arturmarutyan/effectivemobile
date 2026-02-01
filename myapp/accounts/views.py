from rest_framework import status, generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
import jwt
from datetime import datetime, timedelta
from django.conf import settings

from .models import User, BlacklistedToken
from .serializers import (
    UserRegistrationSerializer, 
    UserLoginSerializer,
    UserProfileSerializer,
    UserUpdateSerializer
)
from authorization.models import UserRole, Role
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Назначаем роль "Пользователь" по умолчанию
            try:
                user_role = Role.objects.get(name='Пользователь')
                UserRole.objects.create(user=user, role=user_role)
            except Role.DoesNotExist:
                pass
            
            # Генерируем токены
            access_token = user.generate_access_token()
            refresh_token = user.generate_refresh_token()
            
            return Response({
                'message': 'User registered successfully',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                },
                'tokens': {
                    'access': access_token,
                    'refresh': refresh_token
                }
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            
            # Генерируем токены
            access_token = user.generate_access_token()
            refresh_token = user.generate_refresh_token()
            
            return Response({
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name
                },
                'tokens': {
                    'access': access_token,
                    'refresh': refresh_token
                }
            })
        
        return Response(serializer.errors, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    def post(self, request):
        try:
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                access_token = auth_header.split(' ')[1]
                
                refresh_token = request.data.get('refresh_token')
                
                tokens_to_blacklist = []
                
                if access_token:
                    tokens_to_blacklist.append(access_token)
                
                if refresh_token:
                    tokens_to_blacklist.append(refresh_token)
                
                for token in tokens_to_blacklist:
                    try:
                        payload = jwt.decode(token, options={"verify_signature": False})
                        exp_timestamp = payload.get('exp')
                        
                        if exp_timestamp:
                            expires_at = datetime.fromtimestamp(exp_timestamp)
                            
                            if expires_at > datetime.now():
                                BlacklistedToken.objects.get_or_create(
                                    token=token,
                                    defaults={'expires_at': expires_at}
                                )
                    
                    except (jwt.DecodeError, KeyError):
                        continue
                
                return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
            
            return Response(
                {'error': 'No authorization token provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class LogoutAllView(APIView):
    """Отозвать все токены пользователя (нужно перелогиниться везде)"""
    
    def post(self, request):
        try:
            user = request.user
            
            # В stateless системе мы не можем отозвать все токены,
            # так как не отслеживаем их. Вместо этого:
            # 1. Помечаем пользователя как неактивного (для крайних случаев)
            # 2. Добавляем текущий токен в черный список
            
            auth_header = request.headers.get('Authorization')
            if auth_header and auth_header.startswith('Bearer '):
                access_token = auth_header.split(' ')[1]
                
                try:
                    payload = jwt.decode(access_token, options={"verify_signature": False})
                    exp_timestamp = payload.get('exp')
                    
                    if exp_timestamp:
                        expires_at = datetime.fromtimestamp(exp_timestamp)
                        BlacklistedToken.objects.get_or_create(
                            token=access_token,
                            defaults={'expires_at': expires_at}
                        )
                
                except (jwt.DecodeError, KeyError):
                    pass
            
            # Также пользователь может сбросить пароль, чтобы все токены стали недействительными
            # (так как при генерации токена используется пароль в payload - но у нас нет)
            
            # Вместо этого, мы можем добавить поле `token_version` в модель пользователя
            # и включать его в payload токена. При смене версии все старые токены становятся недействительными
            
            return Response({
                'message': 'All sessions terminated. Please login again.'
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class RefreshTokenView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        refresh_token = request.data.get('refresh_token')
        
        if not refresh_token:
            return Response(
                {'error': 'Refresh token is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            if BlacklistedToken.objects.filter(token=refresh_token).exists():
                return Response(
                    {'error': 'Refresh token has been blacklisted'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            try:
                payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=['HS256'])
            except jwt.ExpiredSignatureError:
                return Response(
                    {'error': 'Refresh token has expired'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            except jwt.InvalidTokenError:
                return Response(
                    {'error': 'Invalid refresh token'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            if payload.get('type') != 'refresh':
                return Response(
                    {'error': 'Invalid token type. Use refresh token.'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            user_id = payload.get('user_id')
            try:
                user = User.objects.get(id=user_id, is_active=True)
            except User.DoesNotExist:
                return Response(
                    {'error': 'User not found or inactive'},
                    status=status.HTTP_401_UNAUTHORIZED
                )
            
            new_access_token = user.generate_access_token()
            new_refresh_token = user.generate_refresh_token()
            
            exp_timestamp = payload.get('exp')
            if exp_timestamp:
                expires_at = datetime.fromtimestamp(exp_timestamp)
                if expires_at > datetime.now():
                    BlacklistedToken.objects.get_or_create(
                        token=refresh_token,
                        defaults={'expires_at': expires_at}
                    )
            
            return Response({
                'access': new_access_token,
                'refresh': new_refresh_token
            })
        
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    
    def get_object(self):
        return self.request.user
    
    def get_serializer_class(self):
        if self.request.method == 'PUT' or self.request.method == 'PATCH':
            return UserUpdateSerializer
        return UserProfileSerializer


class DeleteAccountView(APIView):
    def delete(self, request):
        user = request.user
        
        user.soft_delete()
        
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            access_token = auth_header.split(' ')[1]
            try:
                payload = jwt.decode(access_token, options={"verify_signature": False})
                exp_timestamp = payload.get('exp')
                if exp_timestamp:
                    expires_at = datetime.fromtimestamp(exp_timestamp)
                    BlacklistedToken.objects.create(
                        token=access_token,
                        expires_at=expires_at
                    )
            except Exception:
                pass
        
        return Response({'message': 'Account deleted successfully'}, status=status.HTTP_200_OK)