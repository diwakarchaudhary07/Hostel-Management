import calendar
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db.models import Sum
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils import timezone

from .models import Complaint, Notice, Room, Staff, Student, Visitor, CustomUser


@login_required(login_url='login')
def student_list(request):
    students = Student.objects.all().order_by('-admission_date')

    # Filters from GET params
    name = request.GET.get('name', '').strip()
    enrollment = request.GET.get('enrollment', '').strip()
    dob = request.GET.get('dob', '').strip()
    mobile = request.GET.get('mobile', '').strip()
    admission = request.GET.get('admission', '').strip()

    if name:
        students = students.filter(student_name__icontains=name)
    if enrollment:
        students = students.filter(enrollment_no__icontains=enrollment)
    if dob:
        # expect yyyy-mm-dd
        students = students.filter(dob=dob)
    if mobile:
        students = students.filter(mobile_no__icontains=mobile)
    if admission:
        students = students.filter(admission_date=admission)

    return render(request, 'hostel_management/students_list.html', {
        'students': students,
        'user_role': request.user.role if hasattr(request.user, 'role') else 'student',
        'filters': {
            'name': name,
            'enrollment': enrollment,
            'dob': dob,
            'mobile': mobile,
            'admission': admission,
        }
    })


@login_required(login_url='login')
def student_add(request):
    if request.method == 'POST':
        student_name = request.POST.get('student_name', '').strip()
        enrollment_no = request.POST.get('enrollment_no', '').strip()
        email = request.POST.get('email', '').strip()
        mobile_no = request.POST.get('mobile_no', '').strip()
        gender = request.POST.get('gender', '')
        dob = request.POST.get('dob', '')
        course = request.POST.get('course', '').strip()
        year = request.POST.get('year', '').strip()
        address = request.POST.get('address', '').strip()
        parent_name = request.POST.get('parent_name', '').strip()
        parent_mobile = request.POST.get('parent_mobile', '').strip()
        profile_image = request.FILES.get('profile_image')
        room_number = request.POST.get('room_number', '').strip()
        admission_date = request.POST.get('admission_date', '')
        status = request.POST.get('status', 'Active')

        if not student_name or not enrollment_no or not email:
            messages.error(request, 'Student name, enrollment number, and email are required.')
        elif Student.objects.filter(enrollment_no__iexact=enrollment_no).exists():
            messages.error(request, 'Enrollment number already exists.')
        elif Student.objects.filter(email__iexact=email).exists():
            messages.error(request, 'A student with that email already exists.')
        else:
            student = Student(
                student_name=student_name,
                enrollment_no=enrollment_no,
                email=email,
                mobile_no=mobile_no,
                gender=gender,
                course=course,
                year=year,
                address=address,
                parent_name=parent_name,
                parent_mobile=parent_mobile,
                profile_image=profile_image,
                room_number=room_number,
                status=status,
            )
            if dob:
                student.dob = dob
            if admission_date:
                student.admission_date = admission_date
            student.save()
            messages.success(request, 'Student record created successfully.')
            return redirect('student_list')

    return render(request, 'hostel_management/student_form.html', {
        'user_role': request.user.role if hasattr(request.user, 'role') else 'student',
    })


@login_required(login_url='login')
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student_name = request.POST.get('student_name', '').strip()
        enrollment_no = request.POST.get('enrollment_no', '').strip()
        email = request.POST.get('email', '').strip()
        mobile_no = request.POST.get('mobile_no', '').strip()
        gender = request.POST.get('gender', '')
        dob = request.POST.get('dob', '')
        course = request.POST.get('course', '').strip()
        year = request.POST.get('year', '').strip()
        address = request.POST.get('address', '').strip()
        parent_name = request.POST.get('parent_name', '').strip()
        parent_mobile = request.POST.get('parent_mobile', '').strip()
        profile_image = request.FILES.get('profile_image')
        room_number = request.POST.get('room_number', '').strip()
        admission_date = request.POST.get('admission_date', '')
        status = request.POST.get('status', 'Active')

        if not student_name:
            messages.error(request, 'Student name is required.')
        else:
            student.student_name = student_name
            student.enrollment_no = enrollment_no or student.enrollment_no
            student.email = email or student.email
            student.mobile_no = mobile_no
            student.gender = gender
            student.course = course
            student.year = year
            student.address = address
            student.parent_name = parent_name
            student.parent_mobile = parent_mobile
            if profile_image:
                student.profile_image = profile_image
            student.room_number = room_number
            if dob:
                student.dob = dob
            if admission_date:
                student.admission_date = admission_date
            student.status = status
            student.save()
            messages.success(request, 'Student record updated successfully.')
            return redirect('student_list')

    return render(request, 'hostel_management/student_form.html', {
        'user_role': request.user.role if hasattr(request.user, 'role') else 'student',
        'student': student,
    })


@login_required(login_url='login')
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == 'POST':
        student.delete()
        messages.success(request, 'Student record deleted.')
        return redirect('student_list')
    # For safety, render a simple confirmation
    return render(request, 'hostel_management/student_confirm_delete.html', {
        'student': student,
    })


@login_required(login_url='login')
def dashboard(request):
    total_students = Student.objects.count()
    total_rooms = Room.objects.count()
    available_rooms = Room.objects.filter(is_available=True).count()
    occupied_rooms = total_rooms - available_rooms
    total_staff = Staff.objects.count()
    total_visitors = Visitor.objects.count()
    pending_fees = Student.objects.filter(fee_status='Pending').count()
    monthly_income = Student.objects.filter(fee_status='Paid').aggregate(total=Sum('monthly_fee'))['total'] or Decimal('0.00')

    recent_admissions = Student.objects.order_by('-admission_date')[:5]
    recent_complaints = Complaint.objects.order_by('-created_at')[:5]
    recent_notices = Notice.objects.order_by('-created_at')[:5]

    monthly_admissions = []
    current = timezone.now().replace(day=1)
    for offset in range(6):
        year = current.year
        month = current.month - offset
        while month <= 0:
            month += 12
            year -= 1
        monthly_admissions.append({
            'label': calendar.month_abbr[month],
            'count': Student.objects.filter(admission_date__year=year, admission_date__month=month).count(),
        })
    monthly_admissions.reverse()

    statistics = [
        {'title': 'Total Students', 'value': total_students, 'icon': '👨‍🎓'},
        {'title': 'Total Rooms', 'value': total_rooms, 'icon': '🏠'},
        {'title': 'Available Rooms', 'value': available_rooms, 'icon': '✅'},
        {'title': 'Occupied Rooms', 'value': occupied_rooms, 'icon': '🛏️'},
        {'title': 'Total Staff', 'value': total_staff, 'icon': '👩‍🏫'},
        {'title': 'Total Visitors', 'value': total_visitors, 'icon': '🧑‍🤝‍🧑'},
        {'title': 'Pending Fees', 'value': pending_fees, 'icon': '💳'},
        {'title': 'Monthly Income', 'value': f'₹{monthly_income:,.2f}', 'icon': '💰'},
    ]

    room_chart = [
        {'label': 'Available', 'value': available_rooms},
        {'label': 'Occupied', 'value': occupied_rooms},
    ]

    user_role = request.user.role if hasattr(request.user, 'role') else 'student'
    dashboard_title = 'Admin Dashboard' if user_role == 'admin' else 'Staff Dashboard' if user_role == 'staff' else 'Student Dashboard'

    context = {
        'statistics': statistics,
        'recent_admissions': recent_admissions,
        'recent_complaints': recent_complaints,
        'recent_notices': recent_notices,
        'monthly_admissions': monthly_admissions,
        'room_chart': room_chart,
        'max_chart_value': max([item['value'] for item in room_chart] or [1]),
        'dashboard_title': dashboard_title,
        'user_role': user_role,
        'user_name': request.user.get_full_name() or request.user.email,
    }
    return render(request, 'hostel_management/dashboard.html', context)


def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, email=email, password=password)
        if user is not None and user.is_active:
            if not user.email_verified:
                messages.error(request, 'Please verify your email before logging in.')
                return render(request, 'hostel_management/auth/login.html')
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.email}!')
            return redirect('dashboard')
        messages.error(request, 'Invalid email or password.')

    return render(request, 'hostel_management/auth/login.html')


def user_logout(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


def register(request):
    if not request.user.is_authenticated or not (request.user.is_superuser or request.user.role == 'admin'):
        messages.error(request, 'Only admins can register new users.')
        return redirect('login')

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        role = request.POST.get('role', 'student')

        if not all([first_name, last_name, email, password, confirm_password]):
            messages.error(request, 'Please fill in all fields.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif CustomUser.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with that email already exists.')
        else:
            user = CustomUser.objects.create_user(
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
                role=role,
                is_active=True,
                email_verified=False,
            )
            token = default_token_generator.make_token(user)
            user.verification_token = token
            user.save(update_fields=['verification_token'])
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            link = request.build_absolute_uri(reverse('verify_email', args=[uid, token]))
            send_mail(
                'Verify your Hostel account',
                f'Hello {user.first_name or user.email},\n\nPlease verify your email by visiting:\n{link}',
                'noreply@hostelmanagement.com',
                [email],
                fail_silently=False,
            )
            messages.success(request, 'User created. A verification email has been sent.')
            return redirect('register')

    return render(request, 'hostel_management/auth/register.html')


def forgot_password(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        user = CustomUser.objects.filter(email__iexact=email).first()
        if user:
            token = default_token_generator.make_token(user)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            link = request.build_absolute_uri(reverse('reset_password', args=[uid, token]))
            send_mail(
                'Reset your Hostel password',
                f'Hello {user.first_name or user.email},\n\nUse the following link to reset your password:\n{link}',
                'noreply@hostelmanagement.com',
                [email],
                fail_silently=False,
            )
        messages.success(request, 'If an account exists for that email, a reset link has been sent.')
        return redirect('login')

    return render(request, 'hostel_management/auth/forgot_password.html')


def verify_email(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.email_verified = True
        user.verification_token = ''
        user.save(update_fields=['email_verified', 'verification_token'])
        messages.success(request, 'Your email has been verified successfully.')
        return redirect('login')

    messages.error(request, 'The verification link is invalid or has expired.')
    return render(request, 'hostel_management/auth/verify_email.html')


def reset_password(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = CustomUser.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, CustomUser.DoesNotExist):
        user = None

    if user is None or not default_token_generator.check_token(user, token):
        messages.error(request, 'The password reset link is invalid or has expired.')
        return render(request, 'hostel_management/auth/reset_password.html')

    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        if not password or password != confirm_password:
            messages.error(request, 'Please enter matching passwords.')
        else:
            user.set_password(password)
            user.save(update_fields=['password'])
            messages.success(request, 'Your password has been reset successfully.')
            return redirect('login')

    return render(request, 'hostel_management/auth/reset_password.html')
