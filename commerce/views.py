from rest_framework import status
from .models import Category
from .serializers import CategorySerializer
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Product, Review
from .serializers import ProductSerializer

from .models import Order
from .serializers import OrderSerializer

from rest_framework import viewsets
from .serializers import ReviewSerializer

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(is_active=True)

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        product.is_active = False
        product.save()
        return Response({"message": "Product deactivated"}, status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def restock(self, request):
        product = self.get_object()
        quantity = request.data.get('quantity')

        if not quantity:
            return Response({"error": "Quantity is required"}, status=400)

        try:
            quantity = int(quantity)
        except ValueError:
            return Response({"error": "Quantity must be an integer"}, status=400)

        product.stock += quantity
        product.save()

        return Response({
            "message": "Stock updated",
            "new_stock": product.stock
        })


    @action(detail=False, methods=['get'])
    def out_of_stock(self):
        products = Product.objects.filter(stock=0, is_active=True)
        serializer = self.get_serializer(products, many=True)
        return Response(serializer.data)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.is_anonymous:
            return Order.objects.none()

        return Order.objects.filter(customer=user)

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)

    @action(detail=True, methods=['post'])
    def cancel(self):
        order = self.get_object()

        if order.status != 'pending':
            return Response(
                {"error": "Cannot cancel an order that is already shipped or delivered."},
                status=status.HTTP_400_BAD_REQUEST
            )

        order.status = 'cancelled'
        order.save()

        return Response({"message": "Order cancelled successfully"})




class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer

    def get_queryset(self):
        return Review.objects.filter(product_id=self.kwargs['product_pk'])

    def perform_create(self, serializer):
        product_id = self.kwargs['product_pk']
        product = Product.objects.get(id=product_id)
        serializer.save(product=product, author=self.request.user)


