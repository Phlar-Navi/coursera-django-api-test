from datetime import date

from django.shortcuts import render

from .models import Cart, MenuItem, Order, OrderItem
from .permissions import IsCustomer, IsManager, IsManagerOrReadOnly
from rest_framework import viewsets, status
from .serializers import CartSerializer, MenuItemSerializer, UserSerializer, OrderItemSerializer, OrderSerializer
from django.contrib.auth.models import User, Group
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter 

# Create your views here.
class MenuItemsViewSet(viewsets.ModelViewSet):
    queryset = MenuItem.objects.all()
    serializer_class = MenuItemSerializer
    permission_classes = [IsManagerOrReadOnly]

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]

    filterset_fields = ['category', 'featured']

    ordering_fields = ['price', 'title']
    ordering = ['price']

    search_fields = ['title']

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
    #permission_classes = [IsCustomer]

    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]

    filterset_fields = ['status', 'date', 'delivery_crew']
    ordering_fields = ['date', 'total']
    ordering = ['-date']

    def get_queryset(self):
        user = self.request.user
        if user.groups.filter(name='Manager').exists():
            return Order.objects.all()
        elif user.groups.filter(name='Delivery crew').exists():
            return Order.objects.filter(delivery_crew=user)
        return Order.objects.filter(user=user)
    
    def retrieve(self, request, pk=None):
        order = self.get_object()
        if (
            request.user.groups.filter(name='Customer').exists()
            and order.user != request.user
        ):
            return Response({"error": "You don't have permission to view this order"}, status=403)
        
        serializer = self.get_serializer(order)
        return Response(serializer.data)
    
    def create(self, request):
        user = request.user
        cart_items = Cart.objects.filter(user=user)
        if not cart_items.exists():
            return Response({"error": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)
        total = sum(item.price for item in cart_items)
        order = Order.objects.create(user=user, total=total, date=date.today())

        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                menu_item=item.menu_item,
                quantity=item.quantity,
                unit_price=item.unit_price,
                price=item.price
            )
        cart_items.delete()
        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    def destroy(self, request, pk=None):
        user = request.user

        if user.groups.filter(name='Manager').exists():
            order = self.get_object()
            order.delete()
            return Response({"message": "Order deleted"}, status=200)
        else:
            return Response({"error": "Only managers can delete orders"}, status=403)
        
    def partial_update(self, request, pk=None):
        user = request.user
        order = self.get_object()
        status = request.data.get('status')
        if user.groups.filter(name='Delivery crew').exists() or user.groups.filter(name='Manager').exists():
            if order.delivery_crew != user:
                return Response({"error": "You are not assigned to this order"}, status=403)
            if status not in [0, 1]:
                return Response({"error": "Invalid status"}, status=400)
            order.status = status
            order.save()
            return Response({"message": "Order status updated"}, status=200)
        
        if user.groups.filter(name='Manager').exists():
            delivery_id = request.data.get('delivery_crew')
            if delivery_id:
                try:
                    order.delivery_crew = User.objects.get(id=delivery_id)
                except User.DoesNotExist:
                    return Response({"error": "Delivery crew member not found"}, status=404)
            if status in [0, 1]:
                order.status = status
            order.save()
            return Response({"message": "Order updated"}, status=200)
            
        return Response({"error": "Only delivery crew members can update orders"}, status=403)