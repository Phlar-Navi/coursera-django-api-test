from django.shortcuts import render

from .models import Cart, MenuItem, Order, OrderItem
from .permissions import IsCustomer, IsManager, IsManagerOrReadOnly
from rest_framework import viewsets, status
from .serializers import CartSerializer, MenuItemSerializer, UserSerializer, OrderItemSerializer, OrderSerializer
from django.contrib.auth.models import User, Group
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated  

# Create your views here.
class MenuItemsViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsManagerOrReadOnly]

    def get_queryset(self):
        queryset = MenuItem.objects.all()
        category = self.request.query_params.get('category')
        if category is not None:
            queryset = queryset.filter(category__slug=category)
        return queryset
    
class GroupUsersView(APIView):
    permission_classes = [IsManager]

    group_name = None

    def get_group(self):
        return Group.objects.get(name=self.group_name)

    def get(self, request):
        group = self.get_group()
        users = group.user_set.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        user_id = request.data.get('user_id')

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=404)
        
        group = self.get_group()
        user.groups.add(group)

        return Response({'message': f'User {user.username} added to group {group.name}'}, status=status.HTTP_201_CREATED)

class GroupUserRemoveView(APIView):
    permission_classes = [IsManager]

    group_name = None

    def delete(self, request, userId):
        try:
            user = User.objects.get(id=userId)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)

        group = Group.objects.get(name=self.group_name)

        if not user.groups.filter(name=self.group_name).exists():
            return Response({"error": "User not in group"}, status=404)

        user.groups.remove(group)

        return Response({"message": "User removed"}, status=200)

class ManagerUsersView(GroupUsersView):
    group_name = 'Manager'

class ManagerUserRemoveView(GroupUserRemoveView):
    group_name = 'Manager'


class DeliveryCrewUsersView(GroupUsersView):
    group_name = 'Delivery crew'

class DeliveryCrewUserRemoveView(GroupUserRemoveView):
    group_name = 'Delivery crew'

class CartViewSet(viewsets.ModelViewSet):
    queryset = Cart.objects.all()
    serializer_class = CartSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        user = self.request.user
        if user.is_anonymous:
            return Cart.objects.none()
        return Cart.objects.filter(user=user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class OrdersViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        user = self.request.user
        if user.is_anonymous:
            return Order.objects.none()
        
        return Order.objects.filter(user=user)