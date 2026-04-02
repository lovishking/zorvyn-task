from datetime import date

from rest_framework import serializers

from finance.models import FinancialRecord, User


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user CRUD operations.

    Handles password hashing on create/update and enforces that new
    users always provide a password.
    """

    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'role',
            'is_active',
            'password',
        ]

    def validate_role(self, value):
        valid_roles = {choice[0] for choice in User.Role.choices}
        if value not in valid_roles:
            raise serializers.ValidationError(
                f'Invalid role. Must be one of: {", ".join(sorted(valid_roles))}'
            )
        return value

    def validate_email(self, value):
        if value and '@' not in value:
            raise serializers.ValidationError('Enter a valid email address.')
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get('password'):
            raise serializers.ValidationError({'password': 'Password is required for new users.'})
        if attrs.get('username'):
            attrs['username'] = attrs['username'].strip()
        return attrs

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class FinancialRecordSerializer(serializers.ModelSerializer):
    """Serializer for financial records with validation rules.

    Enforces: positive amount, non-blank category, notes <= 1000 chars,
    and date not in the future.
    """

    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = FinancialRecord
        fields = [
            'id',
            'amount',
            'record_type',
            'category',
            'date',
            'notes',
            'created_by',
            'created_by_username',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_by', 'created_by_username', 'created_at', 'updated_at']

    def validate_category(self, value):
        cleaned = value.strip()
        if not cleaned:
            raise serializers.ValidationError('Category cannot be empty.')
        return cleaned

    def validate_notes(self, value):
        if len(value) > 1000:
            raise serializers.ValidationError('Notes cannot exceed 1000 characters.')
        return value

    def validate_date(self, value):
        if value > date.today():
            raise serializers.ValidationError('Date cannot be in the future.')
        return value
