import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import os

# إعدادات المولد
FILE_PATH = "data/uploads/saudi_abayas_sales.csv"
NUM_ROWS = 1000       
OUTLIERS_COUNT = 10   
DUPLICATES_COUNT = 50 

# محاكاة قاعدة عملاء (200 عميل فقط لنحصل على تكرار في الشراء)
CUSTOMERS_POOL = [f"05{random.randint(10000000, 99999999)}" for _ in range(200)]

PRODUCTS = {
    "عباية رأس كلاسيك": (150, 300),
    "عباية كتف مطرزة": (300, 800),
    "عباية لينن صيفية": (250, 500),
    "عباية شتوية مخمل": (400, 900),
    "طرحة ليزر": (30, 80),
    "نقاب مقوى": (25, 60)
}

CITIES = ["الرياض", "جدة", "الدمام", "مكة", "المدينة", "أبها", "تبوك"]
STATUS_CHOICES = ["مكتمل", "مكتمل", "مكتمل", "مكتمل", "مسترجع"] 

def generate_synthetic_data():
    print("🔄 جاري توليد بيانات المتجر (مع عملاء متكررين)...")
    
    data = []
    start_date = datetime.now() - timedelta(days=90)

    for i in range(NUM_ROWS):
        random_days = random.randint(0, 90)
        txn_date = start_date + timedelta(days=random_days)
        
        product = random.choice(list(PRODUCTS.keys()))
        min_price, max_price = PRODUCTS[product]
        price = round(random.uniform(min_price, max_price)) 
        
        qty = np.random.choice([1, 1, 1, 2, 3], p=[0.6, 0.2, 0.1, 0.05, 0.05])
        total_amount = price * qty
        
        city = random.choice(CITIES)
        status = random.choice(STATUS_CHOICES)
        
        # 🆕 إضافة العميل العشوائي
        customer = random.choice(CUSTOMERS_POOL)
        
        data.append({
            "transaction_id": f"INV-{10000+i}",
            "order_date": txn_date.strftime("%Y-%m-%d"),
            "customer_id": customer,  # <--- العمود الجديد المهم للـ K-Means
            "product_name": product,
            "category": "اكسسوارات" if "طرحة" in product or "نقاب" in product else "عبايات",
            "quantity": qty,
            "unit_price": price,
            "amount_sar": total_amount,
            "city": city,
            "status": status
        })

    df = pd.DataFrame(data)

    # إضافة الفخاخ
    print(f"⚠️ حقن {OUTLIERS_COUNT} فواتير شاذة...")
    for _ in range(OUTLIERS_COUNT):
        outlier_row = df.sample(1).iloc[0].to_dict()
        outlier_row["transaction_id"] = f"INV-OUTLIER-{random.randint(1,999)}"
        outlier_row["amount_sar"] = random.randint(15000, 50000)
        outlier_row["customer_id"] = "0500000000" # عميل مشبوه
        df = pd.concat([df, pd.DataFrame([outlier_row])], ignore_index=True)

    print(f"⚠️ حقن {DUPLICATES_COUNT} صفوف مكررة...")
    duplicates = df.sample(DUPLICATES_COUNT)
    df = pd.concat([df, duplicates], ignore_index=True)

    # الحفظ
    os.makedirs(os.path.dirname(FILE_PATH), exist_ok=True)
    df.to_csv(FILE_PATH, index=False, encoding='utf-8-sig')
    
    print(f"✅ تم الحفظ بنجاح: {FILE_PATH}")

if __name__ == "__main__":
    generate_synthetic_data()