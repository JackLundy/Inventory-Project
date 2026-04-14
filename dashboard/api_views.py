from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Product, Job
from .serializers import ProductSerializer, JobSerializer
from myapp.models import TimesheetEntry
from myapp.serializers import TimesheetEntrySerializer


# ─────────────────────────────────────────
#  PRODUCTS
# ─────────────────────────────────────────
class ProductListAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        products = Product.objects.all()
        serializer = ProductSerializer(products, many=True)
        return Response(serializer.data)


class ProductLowStockAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        threshold = int(request.query_params.get('threshold', 10))
        products = Product.objects.filter(quantity__lt=threshold)
        serializer = ProductSerializer(products, many=True)
        return Response({
            'threshold': threshold,
            'count': products.count(),
            'products': serializer.data
        })


class ProductDetailAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            product = Product.objects.get(id=pk)
        except Product.DoesNotExist:
            return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = ProductSerializer(product)
        return Response(serializer.data)


# ─────────────────────────────────────────
#  JOBS
# ─────────────────────────────────────────
class JobListAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        job_status = request.query_params.get('status', None)
        jobs = Job.objects.all().order_by('-created_at')
        if job_status:
            jobs = jobs.filter(status=job_status)
        serializer = JobSerializer(jobs, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = JobSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class JobDetailAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            job = Job.objects.get(id=pk)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = JobSerializer(job)
        return Response(serializer.data)

    def put(self, request, pk):
        try:
            job = Job.objects.get(id=pk)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = JobSerializer(job, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            job = Job.objects.get(id=pk)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)
        job.delete()
        return Response({'message': 'Job deleted'}, status=status.HTTP_204_NO_CONTENT)


class JobStatusUpdateAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            job = Job.objects.get(id=pk)
        except Job.DoesNotExist:
            return Response({'error': 'Job not found'}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get('status')
        if new_status not in ['in_progress', 'completed']:
            return Response(
                {'error': 'Invalid status — must be in_progress or completed'},
                status=status.HTTP_400_BAD_REQUEST
            )
        job.status = new_status
        job.save()
        return Response({
            'message': f'Status updated to {new_status}',
            'job_id': job.id,
            'status': job.status
        })
    

class TimesheetListAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from datetime import datetime, timedelta
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')

        if date_from and date_to:
            entries = TimesheetEntry.objects.filter(
                date__range=[date_from, date_to]
            ).order_by('-submitted_at')
        else:
            week_ago = datetime.now().date() - timedelta(days=7)
            entries = TimesheetEntry.objects.filter(
                date__gte=week_ago
            ).order_by('-submitted_at')

        serializer = TimesheetEntrySerializer(entries, many=True)
        return Response({
            'count': entries.count(),
            'entries': serializer.data
        })