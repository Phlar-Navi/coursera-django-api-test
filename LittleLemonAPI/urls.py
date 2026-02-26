from django.urls import path, include
from .views import MenuItemsViewSet, ManagerUsersView, ManagerUserRemoveView, DeliveryCrewUsersView, DeliveryCrewUserRemoveView, CartViewSet
from rest_framework.routers import DefaultRouter

router = DefaultRouter()
router.register(r'menu-items', MenuItemsViewSet, basename='menu-items')
router.register(r'cart', CartViewSet, basename='cart')

urlpatterns_2 = [
    path('groups/manager/users/', ManagerUsersView.as_view()),
    path('groups/manager/users/<int:userId>/', ManagerUserRemoveView.as_view()),

    path('groups/delivery-crew/users/', DeliveryCrewUsersView.as_view()),
    path('groups/delivery-crew/users/<int:userId>/', DeliveryCrewUserRemoveView.as_view()),
]

urlpatterns = router.urls + urlpatterns_2