from rest_framework import viewsets, status, permissions
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied

from .models import Role, BusinessElement, AccessRule, UserRole
from .serializers import (
    RoleSerializer, 
    BusinessElementSerializer,
    AccessRuleSerializer,
    UserRoleSerializer,
    UserRoleAssignSerializer
)
from accounts.models import User


class IsAdminUser(permissions.BasePermission):
    """Разрешение только для администраторов"""
    
    def has_permission(self, request, view):
        return request.user.is_superuser


class RoleViewSet(viewsets.ModelViewSet):
    """Управление ролями (только для администраторов)"""
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAdminUser]


class BusinessElementViewSet(viewsets.ReadOnlyModelViewSet):
    """Просмотр бизнес-элементов (только для администраторов)"""
    queryset = BusinessElement.objects.all()
    serializer_class = BusinessElementSerializer
    permission_classes = [IsAdminUser]


class AccessRuleViewSet(viewsets.ModelViewSet):
    """Управление правилами доступа (только для администраторов)"""
    queryset = AccessRule.objects.all()
    serializer_class = AccessRuleSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Фильтрация по роли
        role_id = self.request.query_params.get('role_id')
        if role_id:
            queryset = queryset.filter(role_id=role_id)
        
        # Фильтрация по элементу
        element_id = self.request.query_params.get('element_id')
        if element_id:
            queryset = queryset.filter(element_id=element_id)
        
        return queryset.select_related('role', 'element')


class UserRoleViewSet(viewsets.ModelViewSet):
    """Управление назначением ролей пользователям (только для администраторов)"""
    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    permission_classes = [IsAdminUser]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Фильтрация по пользователю
        user_id = self.request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        # Фильтрация по роли
        role_id = self.request.query_params.get('role_id')
        if role_id:
            queryset = queryset.filter(role_id=role_id)
        
        return queryset.select_related('user', 'role', 'assigned_by')
    
    def perform_create(self, serializer):
        serializer.save(assigned_by=self.request.user)
    
    @action(detail=False, methods=['post'])
    def assign_role(self, request):
        """Назначить роль пользователю"""
        serializer = UserRoleAssignSerializer(data=request.data)
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            role_id = serializer.validated_data['role_id']
            
            try:
                user = User.objects.get(id=user_id)
                role = Role.objects.get(id=role_id)
                
                # Проверяем, не назначена ли уже эта роль
                if UserRole.objects.filter(user=user, role=role).exists():
                    return Response(
                        {'error': 'This role is already assigned to the user'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                # Назначаем роль
                user_role = UserRole.objects.create(
                    user=user,
                    role=role,
                    assigned_by=request.user
                )
                
                return Response(
                    UserRoleSerializer(user_role).data,
                    status=status.HTTP_201_CREATED
                )
            
            except User.DoesNotExist:
                return Response(
                    {'error': 'User not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
            except Role.DoesNotExist:
                return Response(
                    {'error': 'Role not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'])
    def remove_role(self, request):
        """Удалить роль у пользователя"""
        serializer = UserRoleAssignSerializer(data=request.data)
        if serializer.is_valid():
            user_id = serializer.validated_data['user_id']
            role_id = serializer.validated_data['role_id']
            
            try:
                user_role = UserRole.objects.get(user_id=user_id, role_id=role_id)
                user_role.delete()
                
                return Response(
                    {'message': 'Role removed successfully'},
                    status=status.HTTP_200_OK
                )
            
            except UserRole.DoesNotExist:
                return Response(
                    {'error': 'Role assignment not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)