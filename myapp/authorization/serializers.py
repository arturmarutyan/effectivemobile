from rest_framework import serializers
from .models import Role, BusinessElement, AccessRule, UserRole
from accounts.models import User


class RoleSerializer(serializers.ModelSerializer):
    """Сериализатор для ролей"""
    
    user_count = serializers.SerializerMethodField(read_only=True)
    access_rules_count = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = Role
        fields = [
            'id', 
            'name', 
            'description', 
            'created_at',
            'user_count',
            'access_rules_count'
        ]
        read_only_fields = ['created_at']
    
    def get_user_count(self, obj):
        """Количество пользователей с этой ролью"""
        return UserRole.objects.filter(role=obj).count()
    
    def get_access_rules_count(self, obj):
        """Количество правил доступа для этой роли"""
        return AccessRule.objects.filter(role=obj).count()
    
    def validate_name(self, value):
        """Проверка уникальности имени роли (регистронезависимая)"""
        if self.instance and self.instance.name.lower() == value.lower():
            return value
        
        if Role.objects.filter(name__iexact=value).exists():
            raise serializers.ValidationError("Роль с таким именем уже существует")
        return value



class BusinessElementSerializer(serializers.ModelSerializer):
    """Сериализатор для бизнес-элементов (ресурсов)"""
    
    access_rules_count = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = BusinessElement
        fields = [
            'id',
            'name',
            'description',
            'created_at',
            'access_rules_count'
        ]
        read_only_fields = ['created_at']
    
    def get_access_rules_count(self, obj):
        """Количество правил доступа для этого элемента"""
        return AccessRule.objects.filter(element=obj).count()
    
    def validate_name(self, value):
        """Проверка уникальности имени элемента"""
        if self.instance and self.instance.name == value:
            return value
        
        if BusinessElement.objects.filter(name=value).exists():
            raise serializers.ValidationError("Элемент с таким именем уже существует")
        return value


class AccessRuleSerializer(serializers.ModelSerializer):
    """Сериализатор для правил доступа"""
    
    role_name = serializers.CharField(source='role.name', read_only=True)
    element_name = serializers.CharField(source='element.name', read_only=True)
    
    class Meta:
        model = AccessRule
        fields = [
            'id',
            'role',
            'role_name',
            'element',
            'element_name',
            'can_read',
            'can_read_all',
            'can_create',
            'can_update',
            'can_update_all',
            'can_delete',
            'can_delete_all',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def validate(self, data):
        """Дополнительная валидация правил доступа"""
        role = data.get('role')
        element = data.get('element')
        
        # Проверяем, существует ли уже такое правило
        if self.instance:
            # При обновлении исключаем текущий экземпляр
            existing = AccessRule.objects.filter(
                role=role,
                element=element
            ).exclude(id=self.instance.id)
        else:
            # При создании проверяем все
            existing = AccessRule.objects.filter(
                role=role,
                element=element
            )
        
        if existing.exists():
            raise serializers.ValidationError({
                'non_field_errors': ['Правило доступа для этой роли и элемента уже существует']
            })
        
        # Валидация логики прав
        if data.get('can_read_all', False):
            # Если можно читать все, то можно читать и свои
            data['can_read'] = True
        
        if data.get('can_update_all', False):
            # Если можно обновлять все, то можно обновлять и свои
            data['can_update'] = True
        
        if data.get('can_delete_all', False):
            # Если можно удалять все, то можно удалять и свои
            data['can_delete'] = True
        
        return data




class UserRoleSerializer(serializers.ModelSerializer):
    """Сериализатор для связей пользователь-роль"""
    
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    user_full_name = serializers.SerializerMethodField(read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)
    role_description = serializers.CharField(source='role.description', read_only=True)
    assigned_by_email = serializers.EmailField(source='assigned_by.email', read_only=True)
    
    class Meta:
        model = UserRole
        fields = [
            'id',
            'user_id',
            'user_email',
            'user_full_name',
            'role',
            'role_name',
            'role_description',
            'assigned_at',
            'assigned_by',
            'assigned_by_email'
        ]
        read_only_fields = ['assigned_at']
    
    def get_user_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"


class UserRoleAssignSerializer(serializers.Serializer):
    """
    Упрощенный сериализатор для назначения роли по ID.
    """
    
    user_id = serializers.IntegerField(required=True)
    role_id = serializers.IntegerField(required=True)
    
    class Meta:
        fields = ['user_id', 'role_id']
    
    def validate(self, data):
        user_id = data.get('user_id')
        role_id = data.get('role_id')
        
        # Проверяем пользователя
        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist:
            raise serializers.ValidationError({
                'user_id': f"Пользователь с ID {user_id} не найден или неактивен"
            })
        
        # Проверяем роль
        try:
            role = Role.objects.get(id=role_id)
        except Role.DoesNotExist:
            raise serializers.ValidationError({
                'role_id': f"Роль с ID {role_id} не найдена"
            })
        
        # Проверяем, не назначена ли уже эта роль
        if UserRole.objects.filter(user=user, role=role).exists():
            raise serializers.ValidationError({
                'error': f"Эта роль уже назначена пользователю"
            })
        
        data['user'] = user
        data['role'] = role
        
        return data
    
    def create(self, validated_data):
        user = validated_data['user']
        role = validated_data['role']
        assigned_by = self.context.get('request').user
        
        return UserRole.objects.create(
            user=user,
            role=role,
            assigned_by=assigned_by
        )