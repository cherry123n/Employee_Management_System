from datetime import date

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsEmployeeOrManager
from .serializers import CalendarQuerySerializer
from .utils import get_month_calendar


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsEmployeeOrManager])
def calendar_data(request):
    today = date.today()
    query = CalendarQuerySerializer(data={
        'year': request.query_params.get('year', today.year),
        'month': request.query_params.get('month', today.month),
    })
    query.is_valid(raise_exception=True)

    data = get_month_calendar(
        request.user,
        query.validated_data['year'],
        query.validated_data['month'],
    )
    return Response(data)