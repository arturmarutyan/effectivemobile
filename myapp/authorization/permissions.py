from rest_framework import permissions
from authorization.models import AccessRule, UserRole, BusinessElement
from business.models import Object


class HasPermission(permissions.BasePermission):
    """Кастомный permission для проверки прав доступа"""
    
    def has_permission(self, request, view):
        if request.user.is_superuser:
            return True
        
        # Получаем метод запроса
        method = request.method
        
        if method == 'GET':
            operation_type = 'read'
        elif method == 'POST':
            operation_type = 'create'
        elif method in ['PUT', 'PATCH']:
            operation_type = 'update'
        elif method == 'DELETE':
            operation_type = 'delete'
        else:
            return False
        
        element_name = getattr(view, 'business_element', None)
        if not element_name:
            if hasattr(view, 'queryset'):
                model_name = view.queryset.model.__name__.lower()
                element_name = model_name + 's'  # objects, users и т.д.
            else:
                return False
        
        try:
            element = BusinessElement.objects.get(name=element_name)
        except BusinessElement.DoesNotExist:
            return False
        
        user_roles = UserRole.objects.filter(user=request.user).values_list('role_id', flat=True)
        
        # Проверяем права доступа для каждой роли
        for role_id in user_roles:
            try:
                access_rule = AccessRule.objects.get(role_id=role_id, element=element)
                
                # Проверяем права в зависимости от типа операции
                if operation_type == 'read':
                    if access_rule.can_read or access_rule.can_read_all:
                        return True
                
                elif operation_type == 'create':
                    if access_rule.can_create:
                        return True
                
                elif operation_type == 'update':
                    if access_rule.can_update or access_rule.can_update_all:
                        return True
                
                elif operation_type == 'delete':
                    if access_rule.can_delete or access_rule.can_delete_all:
                        return True
            
            except AccessRule.DoesNotExist:
                continue
        
        return False
    
    def has_object_permission(self, request, view, obj):
        # Суперпользователи имеют все права
        if request.user.is_superuser:
            return True
        
        # Получаем метод запроса
        method = request.method
        
        if method == 'GET':
            operation_type = 'read'
        elif method in ['PUT', 'PATCH']:
            operation_type = 'update'
        elif method == 'DELETE':
            operation_type = 'delete'
        else:
            return False
        
        element_name = getattr(view, 'business_element', None)
        if not element_name:
            element_name = obj.__class__.__name__.lower() + 's'
        
        try:
            element = BusinessElement.objects.get(name=element_name)
        except BusinessElement.DoesNotExist:
            return False
        
        user_roles = UserRole.objects.filter(user=request.user).values_list('role_id', flat=True)
        
        is_owner = False
        if hasattr(obj, 'owner'):
            is_owner = obj.owner == request.user
        
        for role_id in user_roles:
            try:
                access_rule = AccessRule.objects.get(role_id=role_id, element=element)
                
                if operation_type == 'read':
                    if access_rule.can_read_all or (access_rule.can_read and is_owner):
                        return True
                
                elif operation_type == 'update':
                    if access_rule.can_update_all or (access_rule.can_update and is_owner):
                        return True
                
                elif operation_type == 'delete':
                    if access_rule.can_delete_all or (access_rule.can_delete and is_owner):
                        return True
            
            except AccessRule.DoesNotExist:
                continue
        
        return False