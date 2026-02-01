"""
Утилиты для проверки прав доступа в mock-вьюшках.
"""

from authorization.models import UserRole, AccessRule, BusinessElement


def check_global_permission(user, element_name, action):
    """
    Возвращаем два флага
    - Можем ли делать действие с этим элементом
    - Можем ли делать действие с любым элементом
    """
    if user.is_superuser:
        return True, True
    
    try:
        element = BusinessElement.objects.get(name=element_name)
    except BusinessElement.DoesNotExist:
        return False, False
    
    user_roles = UserRole.objects.filter(user=user).values_list('role_id', flat=True)
    
    has_permission = False
    
    for role_id in user_roles:
        try:
            access_rule = AccessRule.objects.get(role_id=role_id, element=element)
            
            if action == 'read':
                if access_rule.can_read_all:
                    return True, True
                if access_rule.can_read:
                    has_permission = True
            
            elif action == 'create':
                if access_rule.can_create:
                    return True, False
            
            elif action == 'update':
                if access_rule.can_update_all:
                    return True, True
                if access_rule.can_update:
                    has_permission = True
            
            elif action == 'delete':
                if access_rule.can_delete_all:
                    return True, True
                if access_rule.can_delete:
                    has_permission = True
        
        except AccessRule.DoesNotExist:
            continue
    
    return has_permission, False


def check_field_permission(user, element_name, field_name, action, is_owner=False):
    if user.is_superuser:
        return True
    
    try:
        element = BusinessElement.objects.get(name=element_name)
    except BusinessElement.DoesNotExist:
        return False
    
    user_roles = UserRole.objects.filter(user=user).values_list('role_id', flat=True)
    
    for role_id in user_roles:
        try:
            access_rule = AccessRule.objects.get(role_id=role_id, element=element)
            
            # Если режим глобальных прав
            if access_rule.permission_mode == 'global':
                if action == 'read':
                    if is_owner:
                        return access_rule.can_read or access_rule.can_read_all
                    else:
                        return access_rule.can_read_all
                else:  # write
                    if is_owner:
                        return access_rule.can_update or access_rule.can_update_all
                    else:
                        return access_rule.can_update_all
            
            # Если режим прав на уровне полей
            else:
                if action == 'read':
                    if is_owner:
                        return (field_name in access_rule.readable_fields or 
                               field_name in access_rule.readable_all_fields)
                    else:
                        return field_name in access_rule.readable_all_fields
                else:  # write
                    if is_owner:
                        return (field_name in access_rule.writable_fields or 
                               field_name in access_rule.writable_all_fields)
                    else:
                        return field_name in access_rule.writable_all_fields
        
        except AccessRule.DoesNotExist:
            continue
    
    return False

