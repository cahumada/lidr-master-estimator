ESTIMATION_EXAMPLES: list[dict[str, str]] = [
    {
        "meeting_summary": (
            "El cliente necesita una plataforma web de gestión de inventario "
            "con roles por sucursal, alertas de stock mínimo e informes exportables."
        ),
        "estimation": """
## Estimación: Plataforma de Gestión de Inventario

### Desglose de tareas:
1. Diseño UI/UX (wireframes + pantallas clave): 40 horas
2. Backend API CRUD inventario y categorías: 60 horas
3. Autenticación, autorización y roles por sucursal: 20 horas
4. Dashboard con métricas y filtros: 30 horas
5. Testing, QA y despliegue inicial: 25 horas

**Total estimado: 175 horas**
**Equipo recomendado: 2 desarrolladores full-stack + 1 diseñador UX (part-time)**
**Duración estimada: 6-8 semanas**
""".strip(),
    },
    {
        "meeting_summary": (
            "Startup SaaS B2B: onboarding de empresas, facturación recurrente "
            "(Stripe), panel admin y webhooks para integraciones ERP livianas."
        ),
        "estimation": """
## Estimación: SaaS B2B con facturación recurrente

### Desglose de tareas:
1. Modelo multi-tenant y registros de empresa/usuario: 45 horas
2. Flujos de onboarding y verificación de correo: 25 horas
3. Integración Stripe (planes, suscripciones, portal cliente): 50 horas
4. Panel admin (métricas, usuarios, facturas): 40 horas
5. Webhooks salientes + documentación API interna: 30 horas
6. Testing E2E críticos y hardening seguridad: 35 horas

**Total estimado: 225 horas**
**Equipo recomendado: 2 backend + 1 frontend + 1 QA parcial**
**Duración estimada: 8-10 semanas**
""".strip(),
    },
]
