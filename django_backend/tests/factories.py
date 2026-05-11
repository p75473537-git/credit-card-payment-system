import factory
from factory.django import DjangoModelFactory
from django.contrib.auth import get_user_model
from apps.cards.models import Card
from apps.transactions.models import Transaction
from faker import Faker
import uuid

fake = Faker()


class UserFactory(DjangoModelFactory):
    class Meta:
        model = get_user_model()

    username = factory.Sequence(lambda n: f"user_{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")
    password = factory.PostGenerationMethodCall('set_password', 'TestPass123!')
    phone_number = factory.LazyAttribute(lambda _: fake.phone_number())
    is_active = True
    is_staff = False


class AdminFactory(UserFactory):
    is_staff = True
    is_superuser = True
    username = factory.Sequence(lambda n: f"admin_{n}")


class CardFactory(DjangoModelFactory):
    class Meta:
        model = Card

    user = factory.SubFactory(UserFactory)
    card_holder_name = factory.LazyAttribute(lambda _: fake.name().upper())
    masked_card_number = "**** **** **** 1111"
    last_four_digits = "1111"
    card_type = factory.Iterator(['CREDIT', 'DEBIT'])
    expiry_month = "12"
    expiry_year = "2028"
    is_active = True


class TransactionFactory(DjangoModelFactory):
    class Meta:
        model = Transaction

    transaction_id = factory.LazyFunction(lambda: str(uuid.uuid4()))
    transaction_reference = factory.Sequence(lambda n: f"TXN_{n:010d}")
    user = factory.SubFactory(UserFactory)
    card = factory.SubFactory(CardFactory)
    amount = factory.LazyAttribute(lambda _: round(fake.random_number(digits=4) / 100, 2))
    currency = "USD"
    status = factory.Iterator(['PENDING', 'PROCESSING', 'SUCCESS', 'FAILED'])
    description = factory.LazyAttribute(lambda _: fake.sentence())