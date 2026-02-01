"""
Mock-вьюшки для демонстрации системы прав доступа.
В реальном приложении здесь были бы реальные операции с БД.
"""

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from django.http import JsonResponse

from .permissions_checker import (
    check_global_permission, 
    check_field_permission,
)



class ProductListView(APIView):
    """Mock-вьюшка для получения списка товаров"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Проверяем право на чтение товаров
        has_permission, can_access_all = check_global_permission(
            request.user, 'products', 'read'
        )
        
        if not has_permission:
            return Response(
                {'error': 'У вас нет прав на просмотр товаров'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return Response({'results': [{'objects': 'Here is a mock-list of objects'}]},
                        status=status.HTTP_200_OK)
    
    
    def post(self, request):
        """Mock-вьюшка для создания товара"""
        has_permission, _ = check_global_permission(
            request.user, 'products', 'create'
        )
        
        if not has_permission:
            return Response(
                {'error': 'У вас нет прав на создание товаров'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        
        return Response({'new_object': 'New mock object has been created'}, status=status.HTTP_201_CREATED)


class ProductDetailView(APIView):
    """Mock-вьюшка для работы с конкретным товаром"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request, product_id):
        if not product_id.isdigit():
            return Response(
                {'error': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        has_permission, can_view = check_global_permission(
            request.user, 'products', 'read'
        )
        
        
        if not can_view:
            return Response(
                {'error': 'You cannot view this product'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        return Response({'results': 'Here is a mock object'},
                        status=status.HTTP_200_OK)
    
    def put(self, request, product_id):
        """Полное обновление товара"""
        return self._update_product(request, product_id, partial=False)
    
    def patch(self, request, product_id):
        """Частичное обновление товара"""
        return self._update_product(request, product_id, partial=True)
    
    def _get_product(self, product_id):
        # заглушка, так как объекты моковские, наивная проверка
        if product_id.isdigit() and int(product_id) < 100:
            return {'pobject': 'mock-object'}
        return None
            

    def _update_product(self, request, product_id, partial=False):
        # Находим товар
        product = self._get_product(product_id)
        if not product:
            return Response(
                {'error': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        has_permission, can_update = check_global_permission(
            request.user, 'products', 'update'
        )
        
        if not can_update:
            return Response(
                {'error': "You cannot update this product's content"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        
        update_data = request.data.copy()
        
        if partial: # PATCH - частичное обновление
            for field_name, value in update_data.items():
                if field_name in ['id', 'owner_id', 'created_at']:
                    continue
                
                # Проверяем право на запись этого поля
                has_field_permission = check_field_permission(
                    user=request.user,
                    element_name='products',
                    field_name=field_name,
                    action='write',
                )
                
                if not has_field_permission:
                    return Response(
                        {'error': f'У вас нет прав на изменение поля {field_name}'},
                        status=status.HTTP_403_FORBIDDEN
                    )
                
        
        else:  # PUT - полное обновление
            for field in ['name', 'description', 'price', 'quantity', 'category']:
                if field in update_data:
                    product[field] = update_data[field]
        
        
        return Response(product)
    
    def delete(self, request, product_id):
        product = self._get_product(product_id)
        if not product:
            return Response(
                {'error': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Проверяем право на удаление
        has_permission, can_delete = check_global_permission(
            request.user, 'products', 'delete'
        )

        
        if not can_delete:
            return Response(
                {'error': 'У вас нет прав на удаление этого товара'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # здесь моковское удаление
        
        return Response(
            {'message': 'Товар успешно удален'},
            status=status.HTTP_204_NO_CONTENT
        )

