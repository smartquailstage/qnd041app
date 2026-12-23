from django.urls import path
from .views import BusinessSystemProjectDetailView
from .views import NoticiaListView, NoticiaDetailView
from . import views
from .views import (
    SupportTicketListView,
    SupportTicketDetailView,
    HistorialDiagnosticosView,
    
)

app_name = 'business_customer_projects'

urlpatterns = [
    # -------------------------------------------------
    # PROYECTOS
    # -------------------------------------------------
    path('projects/create/', views.create_project, name='create_project'),
    path('projects/<int:project_id>/processes/create/', views.create_process, name='processes'),
    path('projects/<int:project_id>/automation/create/', views.create_automation, name='automation'),
    path('projects/<int:project_id>/ai/create/', views.create_ai, name='ai'),
    path('processes/<int:process_id>/qa_test/create/', views.create_qa_test, name='create_qa_test'),
    path('projects/<int:project_id>/cloud_resource/create/', views.create_cloud_resource, name='create_cloud_resource'),

    path('projects/<int:pk>/', BusinessSystemProjectDetailView.as_view(), name='project_detail'),

    # -------------------------------------------------
    # PAGOS
    # -------------------------------------------------
    path('payment_orders/', views.PaymentOrderListView.as_view(), name='paymentorder_list'),
    path('payment_orders/<int:pk>/', views.PaymentOrderDetailView.as_view(), name='paymentorder_detail'),

    # -------------------------------------------------
    # NOTICIAS
    # -------------------------------------------------
    path('Noticias/', NoticiaListView.as_view(), name='lista'),
    path('Noticias/<int:pk>/', NoticiaDetailView.as_view(), name='detalle'),
    path('Noticias/<int:pk>/metricas/', views.actualizar_metricas, name='actualizar_metricas'),
    path('admin/news/<int:noticia_id>/ebook/', views.admin_noticias_pdf, name='admin_noticias_pdf'),

    # -------------------------------------------------
    # SOPORTE
    # -------------------------------------------------
    path('tickets/', SupportTicketListView.as_view(), name='ticket_list'),
    path('tickets/<int:pk>/', SupportTicketDetailView.as_view(), name='ticket_detail'),

    # -------------------------------------------------
    # 🔐 VERIFICACIÓN DE CONTRATOS
    # -------------------------------------------------

    # 📄 CONTRATO IP
    path(
        'verify/contract/ip/<str:contract_hash_ip>/',
        views.verify_contract,
        name='verify_contract_ip'
    ),
    path(
        'verify/contract/ip/<str:contract_hash_ip>/done/',
        views.verify_contract_done,
        name='contract_ip_verified'
    ),

    # 🧠 CONTRATO DESARROLLO
    path(
        'verify/contract/development/<str:contract_hash_dev>/',
        views.verify_contract_development,
        name='verify_contract_development'
    ),
    path(
        'verify/contract/development/<str:contract_hash_dev>/done/',
        views.verify_contract_development_done,
        name='contract_development_verified'
    ),

    # ☁️ CONTRATO CLOUD
    path(
        'verify/contract/cloud/<str:contract_hash_cloud>/',
        views.verify_contract_cloud,
        name='verify_contract_cloud'
    ),
    path(
        'verify/contract/cloud/<str:contract_hash_cloud>/done/',
        views.verify_contract_cloud_done,
        name='contract_cloud_verified'
    ),

    path('calculadora-vc/', views.evaluar_startup_view, name='calculadora_vc'),
    path('calculadora-vc/resultado/<int:pk>/', views.resultado_diagnostico_view, name='resultado_diagnostico'),
    path('calculadora-vc/historial/', HistorialDiagnosticosView.as_view(), name='historial_diagnosticos'),
    path("ordenes/<int:pk>/comprobante/", views.pdf_comprobante_orden, name="comprobante_orden"),
]


