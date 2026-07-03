"""
==================================================================
 نظام متابعة المشاريع العقارية - ملف واحد فقط (Single File)
==================================================================
طريقة التشغيل:
    1) pip install flask flask-sqlalchemy flask-login
    2) python realestate_app_single.py
    3) افتح المتصفح على: http://127.0.0.1:5000
    4) سجل دخول بـ: admin / admin123  (غيّرها فورًا من صفحة المستخدمين)

كل البيانات بتتخزن في ملف realestate.db (SQLite) جنب السكريبت،
يعني تقدر تشغّله من على أي جهاز فيه بايثون بدون أي إعدادات إضافية.
==================================================================
"""
import os
from datetime import datetime, date

from flask import Flask, request, redirect, url_for, flash, abort, get_flashed_messages
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user, login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from jinja2 import Environment, DictLoader

BASEDIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = "غيرها-لو-هتنشر-البرنامج-فعليا-نص-عشوائي-طويل"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASEDIR, "realestate.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "من فضلك سجل الدخول أولاً"
login_manager.login_message_category = "warning"

# ------------------------------------------------------------------
# محرك القوالب: بيقرأ القوالب من قاموس TEMPLATES بدل ملفات منفصلة
# ------------------------------------------------------------------
TEMPLATES = {
'base.html': '<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n<title>{% block title %}نظام متابعة المشاريع العقارية{% endblock %}</title>\n<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.rtl.min.css" rel="stylesheet">\n<link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">\n<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">\n<link href="{{ url_for(\'static\', filename=\'style.css\') }}" rel="stylesheet">\n</head>\n<body>\n{% if current_user.is_authenticated %}\n<nav class="navbar navbar-expand-lg navbar-dark app-navbar">\n  <div class="container-fluid">\n    <a class="navbar-brand fw-bold" href="{{ url_for(\'dashboard\') }}">\n      <i class="bi bi-building"></i> نظام متابعة المشاريع العقارية\n    </a>\n    <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#nav">\n      <span class="navbar-toggler-icon"></span>\n    </button>\n    <div class="collapse navbar-collapse" id="nav">\n      <ul class="navbar-nav me-auto">\n        <li class="nav-item"><a class="nav-link" href="{{ url_for(\'dashboard\') }}">الرئيسية</a></li>\n        {% if current_user.is_admin %}\n        <li class="nav-item"><a class="nav-link" href="{{ url_for(\'new_site\') }}">إضافة موقع جديد</a></li>\n        <li class="nav-item"><a class="nav-link" href="{{ url_for(\'users\') }}">المستخدمين</a></li>\n        {% endif %}\n      </ul>\n      <ul class="navbar-nav">\n        <li class="nav-item">\n          <a class="nav-link position-relative" href="{{ url_for(\'notifications\') }}">\n            <i class="bi bi-bell"></i> الإشعارات\n            {% if unread_count and unread_count > 0 %}\n            <span class="badge rounded-pill bg-danger">{{ unread_count }}</span>\n            {% endif %}\n          </a>\n        </li>\n        <li class="nav-item dropdown">\n          <a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown">\n            <i class="bi bi-person-circle"></i> {{ current_user.name }}\n          </a>\n          <ul class="dropdown-menu dropdown-menu-end">\n            <li><span class="dropdown-item-text small text-muted">{{ \'أدمن\' if current_user.is_admin else \'محاسب موقع\' }}</span></li>\n            <li><hr class="dropdown-divider"></li>\n            <li><a class="dropdown-item" href="{{ url_for(\'logout\') }}">تسجيل الخروج</a></li>\n          </ul>\n        </li>\n      </ul>\n    </div>\n  </div>\n</nav>\n{% endif %}\n\n<div class="container py-4">\n  {% with messages = get_flashed_messages(with_categories=true) %}\n    {% if messages %}\n      {% for category, message in messages %}\n        <div class="alert alert-{{ category }} alert-dismissible fade show" role="alert">\n          {{ message }}\n          <button type="button" class="btn-close" data-bs-dismiss="alert"></button>\n        </div>\n      {% endfor %}\n    {% endif %}\n  {% endwith %}\n\n  {% block content %}{% endblock %}\n</div>\n\n<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>\n</body>\n</html>\n',
'building_detail.html': '{% extends "base.html" %}\n{% block title %}{{ building.name }}{% endblock %}\n{% block content %}\n\n<div class="d-flex justify-content-between align-items-center mb-3">\n  <div>\n    <h4 class="fw-bold mb-0"><i class="bi bi-building"></i> {{ building.name }}</h4>\n    <div class="text-muted small">\n      <a href="{{ url_for(\'site_detail\', site_id=building.site_id) }}">{{ building.site.name }}</a>\n    </div>\n  </div>\n  <a href="{{ url_for(\'new_unit\', building_id=building.id) }}" class="btn btn-brand">\n    <i class="bi bi-plus-lg"></i> إضافة وحدة\n  </a>\n</div>\n\n<div class="row g-3 mb-4">\n  <div class="col-4"><div class="stat-box"><div class="stat-value">{{ units|length }}</div><div class="stat-label">إجمالي الوحدات</div></div></div>\n  <div class="col-4"><div class="stat-box"><div class="stat-value text-success">{{ sold_count }}</div><div class="stat-label">مباعة</div></div></div>\n  <div class="col-4"><div class="stat-box"><div class="stat-value text-danger">{{ available_count }}</div><div class="stat-label">متبقية</div></div></div>\n</div>\n\n<div class="card">\n  <div class="card-header bg-white">الوحدات</div>\n  <div class="card-body p-0">\n    {% if not units %}\n      <p class="text-muted p-3 mb-0">لا توجد وحدات مضافة بعد.</p>\n    {% else %}\n    <div class="table-responsive">\n      <table class="table table-hover mb-0 align-middle">\n        <thead>\n          <tr>\n            <th>رقم الوحدة</th>\n            <th>الدور</th>\n            <th>المساحة</th>\n            <th>السعر</th>\n            <th>الحالة</th>\n            <th>العميل</th>\n            <th>المتبقي</th>\n            <th></th>\n          </tr>\n        </thead>\n        <tbody>\n          {% for u in units %}\n          <tr>\n            <td class="fw-bold">{{ u.unit_number }}</td>\n            <td>{{ u.floor or \'-\' }}</td>\n            <td>{{ u.area or \'-\' }}</td>\n            <td>{{ "%.0f"|format(u.price) }}</td>\n            <td>\n              {% if u.status == \'sold\' %}\n                <span class="badge bg-success">مباعة</span>\n              {% else %}\n                <span class="badge bg-secondary">متاحة</span>\n              {% endif %}\n            </td>\n            <td>{{ u.sale.buyer_name if u.sale else \'-\' }}</td>\n            <td>{{ "%.0f"|format(u.sale.remaining) if u.sale else \'-\' }}</td>\n            <td>\n              {% if u.status == \'sold\' %}\n                <a href="{{ url_for(\'sale_detail\', sale_id=u.sale.id) }}" class="btn btn-sm btn-outline-secondary">تفاصيل البيع</a>\n              {% else %}\n                <a href="{{ url_for(\'sell_unit\', unit_id=u.id) }}" class="btn btn-sm btn-brand">تسجيل بيع</a>\n              {% endif %}\n            </td>\n          </tr>\n          {% endfor %}\n        </tbody>\n      </table>\n    </div>\n    {% endif %}\n  </div>\n</div>\n{% endblock %}\n',
'building_form.html': '{% extends "base.html" %}\n{% block title %}عمارة جديدة{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-6">\n    <div class="card">\n      <div class="card-header bg-white">إضافة عمارة جديدة في {{ site.name }}</div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">اسم / رقم العمارة</label>\n            <input type="text" name="name" class="form-control" required placeholder="مثال: عمارة A1">\n          </div>\n          <button class="btn btn-brand">حفظ</button>\n          <a href="{{ url_for(\'site_detail\', site_id=site.id) }}" class="btn btn-outline-secondary">إلغاء</a>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'dashboard.html': '{% extends "base.html" %}\n{% block title %}الرئيسية{% endblock %}\n{% block content %}\n\n<div class="d-flex justify-content-between align-items-center mb-4">\n  <h4 class="fw-bold mb-0">\n    {% if current_user.is_admin %}نظرة عامة على كل المواقع{% else %}مواقعي{% endif %}\n  </h4>\n  {% if current_user.is_admin %}\n  <a href="{{ url_for(\'new_site\') }}" class="btn btn-brand"><i class="bi bi-plus-lg"></i> موقع جديد</a>\n  {% endif %}\n</div>\n\n{% if not summary %}\n  <div class="alert alert-info">لا توجد مواقع بعد.</div>\n{% endif %}\n\n<div class="row g-4">\n  {% for row in summary %}\n  <div class="col-md-6 col-lg-4">\n    <a href="{{ url_for(\'site_detail\', site_id=row.site.id) }}" class="text-decoration-none text-dark">\n      <div class="card site-card h-100">\n        <div class="card-body">\n          <h5 class="fw-bold mb-1"><i class="bi bi-geo-alt-fill text-warning"></i> {{ row.site.name }}</h5>\n          <div class="text-muted small mb-3">{{ row.site.location or \'\' }}</div>\n\n          <div class="row g-2 text-center mb-2">\n            <div class="col-6">\n              <div class="stat-box">\n                <div class="stat-value">{{ "%.0f"|format(row.total_expenses) }}</div>\n                <div class="stat-label">إجمالي المصروفات (ج.م)</div>\n              </div>\n            </div>\n            <div class="col-6">\n              <div class="stat-box">\n                <div class="stat-value">{{ "%.0f"|format(row.total_collected) }}</div>\n                <div class="stat-label">إجمالي المُحصّل (ج.م)</div>\n              </div>\n            </div>\n          </div>\n\n          <div class="d-flex justify-content-between small mt-2">\n            <span><i class="bi bi-houses"></i> إجمالي الوحدات: <b>{{ row.total_units }}</b></span>\n            <span class="text-success">مباعة: <b>{{ row.sold_units }}</b></span>\n            <span class="text-danger">متبقي: <b>{{ row.remaining_units }}</b></span>\n          </div>\n          {% if row.total_units > 0 %}\n          <div class="progress mt-2">\n            <div class="progress-bar bg-success" style="width: {{ (row.sold_units / row.total_units * 100)|round(1) }}%"></div>\n          </div>\n          {% endif %}\n        </div>\n      </div>\n    </a>\n  </div>\n  {% endfor %}\n</div>\n{% endblock %}\n',
'error.html': '{% extends "base.html" %}\n{% block title %}خطأ{% endblock %}\n{% block content %}\n<div class="text-center py-5">\n  <i class="bi bi-exclamation-triangle text-warning" style="font-size:3rem;"></i>\n  <h4 class="mt-3">{{ message }}</h4>\n  <a href="{{ url_for(\'dashboard\') }}" class="btn btn-brand mt-3">الرجوع للرئيسية</a>\n</div>\n{% endblock %}\n',
'expense_form.html': '{% extends "base.html" %}\n{% block title %}تسجيل مصروف / توريد{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-6">\n    <div class="card">\n      <div class="card-header bg-white">تسجيل مصروف / توريد جديد - {{ site.name }}</div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">النوع</label>\n            <select name="category" class="form-select">\n              <option value="توريد مواد">توريد مواد</option>\n              <option value="مصروف تشغيل">مصروف تشغيل</option>\n              <option value="رواتب">رواتب</option>\n              <option value="مقاولات">مقاولات</option>\n              <option value="أخرى">أخرى</option>\n            </select>\n          </div>\n          {% if site.buildings %}\n          <div class="mb-3">\n            <label class="form-label">العمارة (اختياري)</label>\n            <select name="building_id" class="form-select">\n              <option value="">-- عام على الموقع --</option>\n              {% for b in site.buildings %}\n              <option value="{{ b.id }}">{{ b.name }}</option>\n              {% endfor %}\n            </select>\n          </div>\n          {% endif %}\n          <div class="mb-3">\n            <label class="form-label">البيان / الوصف</label>\n            <input type="text" name="description" class="form-control" placeholder="مثال: توريد أسمنت 50 طن">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">المبلغ (ج.م)</label>\n            <input type="number" step="0.01" name="amount" class="form-control" required>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">التاريخ</label>\n            <input type="date" name="date" class="form-control" value="{{ \'\' }}">\n          </div>\n          <button class="btn btn-brand">حفظ</button>\n          <a href="{{ url_for(\'site_detail\', site_id=site.id) }}" class="btn btn-outline-secondary">إلغاء</a>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'login.html': '{% extends "base.html" %}\n{% block title %}تسجيل الدخول{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-5 col-lg-4">\n    <div class="text-center mb-4 mt-4">\n      <i class="bi bi-building" style="font-size:2.5rem;color:#10233e;"></i>\n      <h4 class="fw-bold mt-2">نظام متابعة المشاريع العقارية</h4>\n    </div>\n    <div class="card">\n      <div class="card-body p-4">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">اسم المستخدم</label>\n            <input type="text" name="username" class="form-control" required autofocus>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">كلمة المرور</label>\n            <input type="password" name="password" class="form-control" required>\n          </div>\n          <button type="submit" class="btn btn-brand w-100">تسجيل الدخول</button>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'notifications.html': '{% extends "base.html" %}\n{% block title %}الإشعارات{% endblock %}\n{% block content %}\n<h4 class="fw-bold mb-3">الإشعارات</h4>\n<div class="card">\n  <div class="card-body p-0">\n    {% if not items %}\n      <p class="text-muted p-3 mb-0">لا توجد إشعارات.</p>\n    {% else %}\n      <ul class="list-group list-group-flush">\n        {% for n in items %}\n        <li class="list-group-item">\n          <a href="{{ n.link or \'#\' }}" class="text-decoration-none text-dark d-flex justify-content-between">\n            <span><i class="bi bi-bell-fill text-warning"></i> {{ n.message }}</span>\n            <span class="small text-muted">{{ n.created_at.strftime(\'%Y-%m-%d %H:%M\') }}</span>\n          </a>\n        </li>\n        {% endfor %}\n      </ul>\n    {% endif %}\n  </div>\n</div>\n{% endblock %}\n',
'sale_detail.html': '{% extends "base.html" %}\n{% block title %}تفاصيل البيع{% endblock %}\n{% block content %}\n\n<div class="mb-3">\n  <a href="{{ url_for(\'building_detail\', building_id=sale.unit.building_id) }}" class="text-decoration-none">\n    <i class="bi bi-arrow-right"></i> رجوع لـ {{ sale.unit.building.name }}\n  </a>\n</div>\n\n<div class="card mb-4">\n  <div class="card-header bg-white">بيانات البيع - وحدة {{ sale.unit.unit_number }}</div>\n  <div class="card-body">\n    <div class="row g-3">\n      <div class="col-md-3"><div class="stat-box"><div class="stat-value">{{ sale.buyer_name }}</div><div class="stat-label">اسم العميل</div></div></div>\n      <div class="col-md-3"><div class="stat-box"><div class="stat-value">{{ "%.0f"|format(sale.sale_price) }}</div><div class="stat-label">سعر البيع (ج.م)</div></div></div>\n      <div class="col-md-3"><div class="stat-box"><div class="stat-value text-success">{{ "%.0f"|format(sale.total_paid) }}</div><div class="stat-label">إجمالي المدفوع (ج.م)</div></div></div>\n      <div class="col-md-3"><div class="stat-box"><div class="stat-value text-danger">{{ "%.0f"|format(sale.remaining) }}</div><div class="stat-label">المتبقي (ج.م)</div></div></div>\n    </div>\n    <div class="mt-3 small text-muted">\n      تليفون العميل: {{ sale.buyer_phone or \'-\' }} |\n      عدد الأقساط: {{ sale.installments_count }} (مدفوع {{ sale.installments_paid_count }})\n      {% if sale.notes %} | ملاحظات: {{ sale.notes }}{% endif %}\n    </div>\n  </div>\n</div>\n\n<div class="card">\n  <div class="card-header bg-white">جدول الأقساط</div>\n  <div class="card-body p-0">\n    {% if not sale.installments %}\n      <p class="text-muted p-3 mb-0">لا توجد أقساط مسجلة لهذه العملية (تم الدفع بالكامل أو بدون تقسيط).</p>\n    {% else %}\n    <div class="table-responsive">\n      <table class="table table-hover mb-0 align-middle">\n        <thead>\n          <tr>\n            <th>#</th>\n            <th>تاريخ الاستحقاق</th>\n            <th>المبلغ (ج.م)</th>\n            <th>الحالة</th>\n            <th>تاريخ الدفع</th>\n            <th>المبلغ المدفوع</th>\n            <th></th>\n          </tr>\n        </thead>\n        <tbody>\n          {% for inst in sale.installments %}\n          <tr>\n            <td>{{ loop.index }}</td>\n            <td>{{ inst.due_date.strftime(\'%Y-%m-%d\') if inst.due_date else \'-\' }}</td>\n            <td>{{ "%.0f"|format(inst.amount) }}</td>\n            <td>\n              {% if inst.status == \'paid\' %}\n                <span class="badge bg-success">مدفوع</span>\n              {% else %}\n                <span class="badge bg-warning text-dark">لم يُدفع بعد</span>\n              {% endif %}\n            </td>\n            <td>{{ inst.paid_date.strftime(\'%Y-%m-%d\') if inst.paid_date else \'-\' }}</td>\n            <td>{{ "%.0f"|format(inst.paid_amount) if inst.paid_amount else \'-\' }}</td>\n            <td>\n              {% if inst.status != \'paid\' %}\n              <form method="POST" action="{{ url_for(\'pay_installment\', installment_id=inst.id) }}" class="d-flex gap-1">\n                <input type="number" step="0.01" name="paid_amount" class="form-control form-control-sm" style="width:100px" value="{{ inst.amount }}">\n                <button class="btn btn-sm btn-brand">تسجيل الدفع</button>\n              </form>\n              {% endif %}\n            </td>\n          </tr>\n          {% endfor %}\n        </tbody>\n      </table>\n    </div>\n    {% endif %}\n  </div>\n</div>\n{% endblock %}\n',
'sell_unit.html': '{% extends "base.html" %}\n{% block title %}تسجيل بيع وحدة{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-7">\n    <div class="card">\n      <div class="card-header bg-white">\n        تسجيل بيع الوحدة رقم {{ unit.unit_number }} - {{ unit.building.name }}\n      </div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="row g-3">\n            <div class="col-md-6">\n              <label class="form-label">اسم العميل</label>\n              <input type="text" name="buyer_name" class="form-control" required>\n            </div>\n            <div class="col-md-6">\n              <label class="form-label">رقم تليفون العميل</label>\n              <input type="text" name="buyer_phone" class="form-control">\n            </div>\n            <div class="col-md-6">\n              <label class="form-label">سعر البيع الإجمالي (ج.م)</label>\n              <input type="number" step="0.01" name="sale_price" class="form-control" required value="{{ unit.price }}">\n            </div>\n            <div class="col-md-6">\n              <label class="form-label">المقدم / الدفعة الأولى (ج.م)</label>\n              <input type="number" step="0.01" name="down_payment" class="form-control" value="0">\n            </div>\n            <div class="col-md-6">\n              <label class="form-label">عدد الأقساط</label>\n              <input type="number" name="installments_count" class="form-control" value="0">\n            </div>\n            <div class="col-md-6">\n              <label class="form-label">تاريخ استحقاق أول قسط</label>\n              <input type="date" name="first_due_date" class="form-control">\n            </div>\n            <div class="col-12">\n              <label class="form-label">ملاحظات</label>\n              <textarea name="notes" class="form-control" rows="2"></textarea>\n            </div>\n          </div>\n          <div class="mt-3">\n            <button class="btn btn-brand">تسجيل البيع</button>\n            <a href="{{ url_for(\'building_detail\', building_id=unit.building_id) }}" class="btn btn-outline-secondary">إلغاء</a>\n          </div>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'site_detail.html': '{% extends "base.html" %}\n{% block title %}{{ site.name }}{% endblock %}\n{% block content %}\n\n<div class="d-flex justify-content-between align-items-center mb-3">\n  <div>\n    <h4 class="fw-bold mb-0"><i class="bi bi-geo-alt-fill text-warning"></i> {{ site.name }}</h4>\n    <div class="text-muted small">{{ site.location or \'\' }}</div>\n  </div>\n  <div class="d-flex gap-2">\n    <a href="{{ url_for(\'new_building\', site_id=site.id) }}" class="btn btn-outline-secondary">\n      <i class="bi bi-plus-lg"></i> عمارة جديدة\n    </a>\n    <a href="{{ url_for(\'new_expense\', site_id=site.id) }}" class="btn btn-brand">\n      <i class="bi bi-plus-lg"></i> تسجيل مصروف / توريد\n    </a>\n  </div>\n</div>\n\n<div class="row g-3 mb-4">\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value">{{ "%.0f"|format(total_expenses) }}</div><div class="stat-label">إجمالي المصروفات (ج.م)</div></div></div>\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value">{{ total_units }}</div><div class="stat-label">إجمالي الوحدات</div></div></div>\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value text-success">{{ sold_units }}</div><div class="stat-label">وحدات مباعة</div></div></div>\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value text-danger">{{ remaining_units }}</div><div class="stat-label">وحدات متبقية</div></div></div>\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value">{{ "%.0f"|format(total_sales_value) }}</div><div class="stat-label">إجمالي قيمة المبيعات (ج.م)</div></div></div>\n  <div class="col-6 col-md-3"><div class="stat-box"><div class="stat-value">{{ "%.0f"|format(total_collected) }}</div><div class="stat-label">إجمالي المُحصّل (ج.م)</div></div></div>\n</div>\n\n<div class="card mb-4">\n  <div class="card-header bg-white">العمارات في هذا الموقع</div>\n  <div class="card-body">\n    {% if not site.buildings %}\n      <p class="text-muted mb-0">لا توجد عمارات مضافة بعد.</p>\n    {% else %}\n    <div class="row g-3">\n      {% for b in site.buildings %}\n      <div class="col-md-4">\n        <a href="{{ url_for(\'building_detail\', building_id=b.id) }}" class="text-decoration-none">\n          <div class="card">\n            <div class="card-body">\n              <h6 class="fw-bold mb-1"><i class="bi bi-building"></i> {{ b.name }}</h6>\n              <div class="small text-muted">عدد الوحدات: {{ b.units|length }}</div>\n            </div>\n          </div>\n        </a>\n      </div>\n      {% endfor %}\n    </div>\n    {% endif %}\n  </div>\n</div>\n\n<div class="card">\n  <div class="card-header bg-white">سجل المصروفات والتوريدات</div>\n  <div class="card-body p-0">\n    {% if not expenses %}\n      <p class="text-muted p-3 mb-0">لا توجد مصروفات مسجلة بعد.</p>\n    {% else %}\n    <div class="table-responsive">\n      <table class="table table-hover mb-0 align-middle">\n        <thead>\n          <tr>\n            <th>التاريخ</th>\n            <th>النوع</th>\n            <th>العمارة</th>\n            <th>البيان</th>\n            <th>المبلغ (ج.م)</th>\n            <th>أُدخل بواسطة</th>\n          </tr>\n        </thead>\n        <tbody>\n          {% for e in expenses %}\n          <tr>\n            <td>{{ e.date.strftime(\'%Y-%m-%d\') if e.date else \'\' }}</td>\n            <td><span class="badge bg-secondary">{{ e.category or \'-\' }}</span></td>\n            <td>{{ e.building.name if e.building else \'-\' }}</td>\n            <td>{{ e.description or \'-\' }}</td>\n            <td class="fw-bold">{{ "%.0f"|format(e.amount) }}</td>\n            <td class="small text-muted">{{ e.entered_by_user.name if e.entered_by_user else \'-\' }}</td>\n          </tr>\n          {% endfor %}\n        </tbody>\n      </table>\n    </div>\n    {% endif %}\n  </div>\n</div>\n\n{% endblock %}\n',
'site_form.html': '{% extends "base.html" %}\n{% block title %}موقع جديد{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-6">\n    <div class="card">\n      <div class="card-header bg-white">إضافة موقع جديد</div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">اسم الموقع / المشروع</label>\n            <input type="text" name="name" class="form-control" required>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">العنوان / المنطقة</label>\n            <input type="text" name="location" class="form-control">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">ملاحظات</label>\n            <textarea name="notes" class="form-control" rows="3"></textarea>\n          </div>\n          <button class="btn btn-brand">حفظ</button>\n          <a href="{{ url_for(\'dashboard\') }}" class="btn btn-outline-secondary">إلغاء</a>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'unit_form.html': '{% extends "base.html" %}\n{% block title %}وحدة جديدة{% endblock %}\n{% block content %}\n<div class="row justify-content-center">\n  <div class="col-md-6">\n    <div class="card">\n      <div class="card-header bg-white">إضافة وحدة جديدة في {{ building.name }}</div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">رقم الوحدة</label>\n            <input type="text" name="unit_number" class="form-control" required placeholder="مثال: 101">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">الدور</label>\n            <input type="text" name="floor" class="form-control" placeholder="مثال: الأول">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">المساحة (م²)</label>\n            <input type="number" step="0.01" name="area" class="form-control">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">السعر (ج.م)</label>\n            <input type="number" step="0.01" name="price" class="form-control" required>\n          </div>\n          <button class="btn btn-brand">حفظ</button>\n          <a href="{{ url_for(\'building_detail\', building_id=building.id) }}" class="btn btn-outline-secondary">إلغاء</a>\n        </form>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
'users.html': '{% extends "base.html" %}\n{% block title %}إدارة المستخدمين{% endblock %}\n{% block content %}\n\n<div class="row g-4">\n  <div class="col-md-5">\n    <div class="card">\n      <div class="card-header bg-white">إضافة مستخدم جديد (محاسب موقع)</div>\n      <div class="card-body">\n        <form method="POST">\n          <div class="mb-3">\n            <label class="form-label">الاسم بالكامل</label>\n            <input type="text" name="name" class="form-control" required>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">اسم المستخدم (للدخول)</label>\n            <input type="text" name="username" class="form-control" required>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">البريد الإلكتروني</label>\n            <input type="email" name="email" class="form-control">\n          </div>\n          <div class="mb-3">\n            <label class="form-label">كلمة المرور</label>\n            <input type="password" name="password" class="form-control" required>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">الصلاحية</label>\n            <select name="role" class="form-select">\n              <option value="accountant">محاسب موقع</option>\n              <option value="admin">أدمن (صلاحية كاملة)</option>\n            </select>\n          </div>\n          <div class="mb-3">\n            <label class="form-label">المواقع المسؤول عنها</label>\n            <select name="site_ids" class="form-select" multiple size="5">\n              {% for s in sites %}\n              <option value="{{ s.id }}">{{ s.name }}</option>\n              {% endfor %}\n            </select>\n            <div class="form-text">اضغط Ctrl لاختيار أكتر من موقع (اختياري للأدمن)</div>\n          </div>\n          <button class="btn btn-brand">إضافة المستخدم</button>\n        </form>\n      </div>\n    </div>\n  </div>\n\n  <div class="col-md-7">\n    <div class="card">\n      <div class="card-header bg-white">قائمة المستخدمين</div>\n      <div class="card-body p-0">\n        <div class="table-responsive">\n          <table class="table table-hover mb-0 align-middle">\n            <thead>\n              <tr>\n                <th>الاسم</th>\n                <th>اسم المستخدم</th>\n                <th>الصلاحية</th>\n                <th>المواقع</th>\n                <th>الحالة</th>\n                <th></th>\n              </tr>\n            </thead>\n            <tbody>\n              {% for u in users %}\n              <tr>\n                <td>{{ u.name }}</td>\n                <td>{{ u.username }}</td>\n                <td>{{ \'أدمن\' if u.is_admin else \'محاسب\' }}</td>\n                <td class="small">{{ u.sites|map(attribute=\'name\')|join(\'، \') or \'-\' }}</td>\n                <td>\n                  {% if u.active_flag %}\n                    <span class="badge bg-success">فعّال</span>\n                  {% else %}\n                    <span class="badge bg-secondary">موقوف</span>\n                  {% endif %}\n                </td>\n                <td>\n                  {% if u.id != current_user.id %}\n                  <form method="POST" action="{{ url_for(\'toggle_user\', user_id=u.id) }}">\n                    <button class="btn btn-sm btn-outline-secondary">\n                      {{ \'إيقاف\' if u.active_flag else \'تفعيل\' }}\n                    </button>\n                  </form>\n                  {% endif %}\n                </td>\n              </tr>\n              {% endfor %}\n            </tbody>\n          </table>\n        </div>\n      </div>\n    </div>\n  </div>\n</div>\n{% endblock %}\n',
}

jinja_env = Environment(loader=DictLoader(TEMPLATES))
jinja_env.globals["url_for"] = url_for
jinja_env.globals["get_flashed_messages"] = get_flashed_messages
jinja_env.globals["current_user"] = current_user


def render(template_name, **context):
    return jinja_env.get_template(template_name).render(**context)


# ------------------------------------------------------------------
# النماذج (Models)
# ------------------------------------------------------------------
user_sites = db.Table(
    "user_sites",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("site_id", db.Integer, db.ForeignKey("site.id"), primary_key=True),
)


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="accountant")
    active_flag = db.Column(db.Boolean, default=True)

    sites = db.relationship("Site", secondary=user_sites, back_populates="accountants")

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    @property
    def is_admin(self):
        return self.role == "admin"


class Site(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(200))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    accountants = db.relationship("User", secondary=user_sites, back_populates="sites")
    buildings = db.relationship("Building", backref="site", cascade="all,delete-orphan")
    expenses = db.relationship("Expense", backref="site", cascade="all,delete-orphan")


class Building(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey("site.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    units = db.relationship("Unit", backref="building", cascade="all,delete-orphan")


class Unit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    building_id = db.Column(db.Integer, db.ForeignKey("building.id"), nullable=False)
    unit_number = db.Column(db.String(50), nullable=False)
    floor = db.Column(db.String(20))
    area = db.Column(db.Float)
    price = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default="available")
    sale = db.relationship("Sale", backref="unit", uselist=False, cascade="all,delete-orphan")


class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    unit_id = db.Column(db.Integer, db.ForeignKey("unit.id"), nullable=False, unique=True)
    buyer_name = db.Column(db.String(150), nullable=False)
    buyer_phone = db.Column(db.String(50))
    sale_price = db.Column(db.Float, nullable=False)
    down_payment = db.Column(db.Float, default=0)
    sale_date = db.Column(db.Date, default=datetime.utcnow)
    notes = db.Column(db.Text)
    entered_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    installments = db.relationship("Installment", backref="sale", cascade="all,delete-orphan",
                                    order_by="Installment.due_date")

    @property
    def total_paid(self):
        paid = sum(i.paid_amount or 0 for i in self.installments)
        return (self.down_payment or 0) + paid

    @property
    def remaining(self):
        return self.sale_price - self.total_paid

    @property
    def installments_count(self):
        return len(self.installments)

    @property
    def installments_paid_count(self):
        return len([i for i in self.installments if i.status == "paid"])


class Installment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sale.id"), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    due_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="pending")
    paid_date = db.Column(db.Date)
    paid_amount = db.Column(db.Float, default=0)
    entered_by = db.Column(db.Integer, db.ForeignKey("user.id"))


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey("site.id"), nullable=False)
    building_id = db.Column(db.Integer, db.ForeignKey("building.id"), nullable=True)
    category = db.Column(db.String(50))
    description = db.Column(db.String(300))
    amount = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, default=datetime.utcnow)
    entered_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    building = db.relationship("Building")
    entered_by_user = db.relationship("User")


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(500))
    link = db.Column(db.String(200))
    is_read = db.Column(db.Boolean, default=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ------------------------------------------------------------------
# دوال مساعدة
# ------------------------------------------------------------------
def notify_admins(message, link=""):
    """يسجل إشعار داخلي لكل الأدمن (بدون إيميل في النسخة دي)"""
    admins = User.query.filter_by(role="admin", active_flag=True).all()
    for admin in admins:
        db.session.add(Notification(message=message, link=link, user_id=admin.id))
    db.session.commit()


def user_can_access_site(user, site):
    return user.is_admin or site in user.sites


def require_site_access(site):
    if not user_can_access_site(current_user, site):
        abort(403)


@app.context_processor
def inject_notifications():
    if current_user.is_authenticated:
        unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return dict(unread_count=unread)
    return dict(unread_count=0)


# ------------------------------------------------------------------
# المسارات (نفس منطق النسخة الكاملة، بس هنا في ملف واحد)
# ------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()
        if user and user.active_flag and user.check_password(password):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("اسم المستخدم أو كلمة المرور غير صحيحة", "danger")
    return render("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    sites = Site.query.order_by(Site.name).all() if current_user.is_admin else current_user.sites
    summary = []
    for s in sites:
        total_expenses = sum(e.amount for e in s.expenses)
        all_units = Unit.query.join(Building).filter(Building.site_id == s.id).all()
        total_units = len(all_units)
        sold_units = len([u for u in all_units if u.status == "sold"])
        total_sales_value = sum(u.sale.sale_price for u in all_units if u.sale)
        total_collected = sum(u.sale.total_paid for u in all_units if u.sale)
        summary.append(dict(site=s, total_expenses=total_expenses, total_units=total_units,
                             sold_units=sold_units, remaining_units=total_units - sold_units,
                             total_sales_value=total_sales_value, total_collected=total_collected))
    return render("dashboard.html", summary=summary)


@app.route("/sites/new", methods=["GET", "POST"])
@login_required
def new_site():
    if not current_user.is_admin:
        abort(403)
    if request.method == "POST":
        db.session.add(Site(name=request.form["name"], location=request.form.get("location"),
                             notes=request.form.get("notes")))
        db.session.commit()
        flash("تم إضافة الموقع بنجاح", "success")
        return redirect(url_for("dashboard"))
    return render("site_form.html")


@app.route("/site/<int:site_id>")
@login_required
def site_detail(site_id):
    site = Site.query.get_or_404(site_id)
    require_site_access(site)
    expenses = Expense.query.filter_by(site_id=site.id).order_by(Expense.date.desc()).all()
    total_expenses = sum(e.amount for e in expenses)
    all_units = Unit.query.join(Building).filter(Building.site_id == site.id).all()
    total_units = len(all_units)
    sold_units = len([u for u in all_units if u.status == "sold"])
    total_sales_value = sum(u.sale.sale_price for u in all_units if u.sale)
    total_collected = sum(u.sale.total_paid for u in all_units if u.sale)
    return render("site_detail.html", site=site, expenses=expenses, total_expenses=total_expenses,
                   total_units=total_units, sold_units=sold_units, remaining_units=total_units - sold_units,
                   total_sales_value=total_sales_value, total_collected=total_collected)


@app.route("/site/<int:site_id>/building/new", methods=["GET", "POST"])
@login_required
def new_building(site_id):
    site = Site.query.get_or_404(site_id)
    require_site_access(site)
    if request.method == "POST":
        db.session.add(Building(site_id=site.id, name=request.form["name"]))
        db.session.commit()
        flash("تم إضافة العمارة بنجاح", "success")
        return redirect(url_for("site_detail", site_id=site.id))
    return render("building_form.html", site=site)


@app.route("/building/<int:building_id>")
@login_required
def building_detail(building_id):
    building = Building.query.get_or_404(building_id)
    require_site_access(building.site)
    units = Unit.query.filter_by(building_id=building.id).order_by(Unit.unit_number).all()
    sold = [u for u in units if u.status == "sold"]
    return render("building_detail.html", building=building, units=units,
                   sold_count=len(sold), available_count=len(units) - len(sold))


@app.route("/building/<int:building_id>/unit/new", methods=["GET", "POST"])
@login_required
def new_unit(building_id):
    building = Building.query.get_or_404(building_id)
    require_site_access(building.site)
    if request.method == "POST":
        db.session.add(Unit(building_id=building.id, unit_number=request.form["unit_number"],
                             floor=request.form.get("floor"), area=request.form.get("area") or None,
                             price=float(request.form.get("price") or 0)))
        db.session.commit()
        flash("تم إضافة الوحدة بنجاح", "success")
        return redirect(url_for("building_detail", building_id=building.id))
    return render("unit_form.html", building=building)


@app.route("/unit/<int:unit_id>/sell", methods=["GET", "POST"])
@login_required
def sell_unit(unit_id):
    unit = Unit.query.get_or_404(unit_id)
    require_site_access(unit.building.site)
    if unit.status == "sold":
        flash("الوحدة مباعة بالفعل", "warning")
        return redirect(url_for("building_detail", building_id=unit.building_id))

    if request.method == "POST":
        sale_price = float(request.form["sale_price"])
        down_payment = float(request.form.get("down_payment") or 0)
        installments_count = int(request.form.get("installments_count") or 0)
        first_due = request.form.get("first_due_date")

        sale = Sale(unit_id=unit.id, buyer_name=request.form["buyer_name"],
                    buyer_phone=request.form.get("buyer_phone"), sale_price=sale_price,
                    down_payment=down_payment, notes=request.form.get("notes"), entered_by=current_user.id)
        db.session.add(sale)
        unit.status = "sold"

        remaining = sale_price - down_payment
        if installments_count > 0 and remaining > 0:
            each = round(remaining / installments_count, 2)
            try:
                due = datetime.strptime(first_due, "%Y-%m-%d").date() if first_due else date.today()
            except ValueError:
                due = date.today()
            for i in range(installments_count):
                month = due.month - 1 + i
                year = due.year + month // 12
                month = month % 12 + 1
                day = min(due.day, 28)
                db.session.add(Installment(sale=sale, amount=each, due_date=date(year, month, day)))

        db.session.commit()
        notify_admins(
            f"محاسب {current_user.name} سجل بيع الوحدة {unit.unit_number} في "
            f"{unit.building.name} - {unit.building.site.name} بقيمة {sale_price:,.0f} جنيه",
            link=url_for("building_detail", building_id=unit.building_id))
        flash("تم تسجيل عملية البيع بنجاح", "success")
        return redirect(url_for("building_detail", building_id=unit.building_id))

    return render("sell_unit.html", unit=unit)


@app.route("/sale/<int:sale_id>")
@login_required
def sale_detail(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    require_site_access(sale.unit.building.site)
    return render("sale_detail.html", sale=sale)


@app.route("/installment/<int:installment_id>/pay", methods=["POST"])
@login_required
def pay_installment(installment_id):
    inst = Installment.query.get_or_404(installment_id)
    require_site_access(inst.sale.unit.building.site)
    paid_amount = float(request.form.get("paid_amount") or inst.amount)
    inst.status = "paid"
    inst.paid_date = date.today()
    inst.paid_amount = paid_amount
    inst.entered_by = current_user.id
    db.session.commit()
    notify_admins(
        f"محاسب {current_user.name} سجل دفعة قسط بقيمة {paid_amount:,.0f} جنيه "
        f"للعميل {inst.sale.buyer_name} - وحدة {inst.sale.unit.unit_number}",
        link=url_for("sale_detail", sale_id=inst.sale.id))
    flash("تم تسجيل الدفعة بنجاح", "success")
    return redirect(url_for("sale_detail", sale_id=inst.sale.id))


@app.route("/site/<int:site_id>/expense/new", methods=["GET", "POST"])
@login_required
def new_expense(site_id):
    site = Site.query.get_or_404(site_id)
    require_site_access(site)
    if request.method == "POST":
        exp = Expense(site_id=site.id, building_id=request.form.get("building_id") or None,
                      category=request.form.get("category"), description=request.form.get("description"),
                      amount=float(request.form["amount"]),
                      date=datetime.strptime(request.form["date"], "%Y-%m-%d").date()
                      if request.form.get("date") else date.today(), entered_by=current_user.id)
        db.session.add(exp)
        db.session.commit()
        notify_admins(
            f"محاسب {current_user.name} أضاف {exp.category or 'مصروف'} بقيمة "
            f"{exp.amount:,.0f} جنيه في موقع {site.name}", link=url_for("site_detail", site_id=site.id))
        flash("تم تسجيل المصروف/التوريد بنجاح", "success")
        return redirect(url_for("site_detail", site_id=site.id))
    return render("expense_form.html", site=site)


@app.route("/notifications")
@login_required
def notifications():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    for n in items:
        n.is_read = True
    db.session.commit()
    return render("notifications.html", items=items)


@app.route("/users", methods=["GET", "POST"])
@login_required
def users():
    if not current_user.is_admin:
        abort(403)
    if request.method == "POST":
        u = User(name=request.form["name"], username=request.form["username"],
                 email=request.form.get("email"), role=request.form.get("role", "accountant"))
        u.set_password(request.form["password"])
        site_ids = request.form.getlist("site_ids")
        u.sites = Site.query.filter(Site.id.in_(site_ids)).all() if site_ids else []
        db.session.add(u)
        db.session.commit()
        flash("تم إضافة المستخدم بنجاح", "success")
        return redirect(url_for("users"))
    return render("users.html", users=User.query.order_by(User.id).all(),
                  sites=Site.query.order_by(Site.name).all())


@app.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
def toggle_user(user_id):
    if not current_user.is_admin:
        abort(403)
    u = User.query.get_or_404(user_id)
    if u.id != current_user.id:
        u.active_flag = not u.active_flag
        db.session.commit()
    return redirect(url_for("users"))


@app.errorhandler(403)
def forbidden(e):
    return render("error.html", message="ليس لديك صلاحية للوصول لهذه الصفحة"), 403


@app.errorhandler(404)
def not_found(e):
    return render("error.html", message="الصفحة غير موجودة"), 404


# ------------------------------------------------------------------
# تشغيل البرنامج
# ------------------------------------------------------------------
with app.app_context():
    db.create_all()
    if User.query.count() == 0:
        admin = User(name="المدير العام", username="admin", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print("=" * 55)
        print("تم إنشاء حساب أدمن تلقائي:")
        print("اسم المستخدم: admin   |   كلمة المرور: admin123")
        print("غيّرها من صفحة (المستخدمين) بعد أول دخول")
        print("=" * 55)

if __name__ == "__main__":
    print("\nافتح المتصفح على: http://127.0.0.1:5000\n")
    app.run(host="127.0.0.1", port=5000, debug=True)