from django.urls import path
from .views import AddCardView, ListCardsView, CardDetailView, DeleteCardView, UpdateCardView

urlpatterns = [
    path('add/', AddCardView.as_view(), name='add-card'),
    path('list/', ListCardsView.as_view(), name='list-cards'),
    path('<int:card_id>/', CardDetailView.as_view(), name='card-detail'),
    path('<int:card_id>/delete/', DeleteCardView.as_view(), name='delete-card'),
    path('<int:card_id>/update/', UpdateCardView.as_view(), name='update-card'),
]