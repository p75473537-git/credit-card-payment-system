from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .serializers import CardSerializer, AddCardSerializer
from .models import Card


class AddCardView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        request_body=AddCardSerializer,
        responses={
            201: CardSerializer,
            400: 'Validation error',
            401: 'Authentication required',
        },
        operation_description="""
        Add a new credit/debit card to user's account.

        **Security Notes:**
        - CVV is used for validation only and NOT stored
        - Card number is masked (e.g., **** **** **** 1234)
        - Full card number is never stored in database
        - Card validation includes Luhn algorithm check
        """,
        operation_summary="Add New Card",
        tags=['Card Management']
    )
    def post(self, request):
        serializer = AddCardSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            card = serializer.save()
            return Response({
                'success': True,
                'data': CardSerializer(card).data
            }, status=status.HTTP_201_CREATED)
        return Response({'success': False, 'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


class ListCardsView(APIView):
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        responses={
            200: CardSerializer(many=True),
            401: 'Authentication required',
        },
        operation_description="Get all active cards for the authenticated user",
        operation_summary="List User Cards",
        tags=['Card Management']
    )
    def get(self, request):
        cards = Card.objects.filter(user=request.user, is_active=True)
        return Response({
            'success': True,
            'count': cards.count(),
            'data': CardSerializer(cards, many=True).data
        })