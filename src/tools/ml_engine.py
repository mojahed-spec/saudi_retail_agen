import polars as pl
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from typing import Dict, Any, List
import logging

# إعداد السجلات
logger = logging.getLogger(__name__)

class MLEngine:
    """
    Professional ML Engine (v2.0).
    المميزات:
    - تجميع ديناميكي (Auto-K selection).
    - تنبؤ يفهم المواسم والرواتب (Seasonality Aware).
    - تحليل سببي أعمق.
    """
    
    def __init__(self, df: pl.DataFrame):
        self.df = df
        # نحتاج بيانات أكثر دسامة الآن للتحليل المتقدم
        self.is_sufficient = self.df.height >= 30

    def segment_customers(self) -> Dict[str, Any]:
        """
        Smart Clustering: يحدد عدد المجموعات تلقائياً باستخدام Silhouette Analysis.
        """
        if not self.is_sufficient or "customer_id" not in self.df.columns:
            return {"status": "skipped", "reason": "بيانات غير كافية أو لا يوجد معرف عملاء"}

        # 1. تجهيز البيانات (RFM: Recency, Frequency, Monetary)
        # نحول التاريخ لآخر يوم شراء لحساب الـ Recency
        max_date = self.df["order_date"].max()
        
        customer_metrics = (
            self.df.group_by("customer_id")
            .agg([
                pl.count("order_date").alias("frequency"),
                pl.sum("amount_sar").alias("monetary"),
                # حساب عدد الأيام منذ آخر شراء (Recency proxy)
                (max_date - pl.max("order_date")).dt.total_days().alias("recency")
            ])
            .filter(pl.col("monetary") > 0)
        )

        # تحويل لـ Numpy للمعالجة + التطبيع (Scaling)
        # التطبيع مهم جداً لأن "المبلغ" (الآلاف) أكبر بكثير من "التكرار" (الآحاد)
        features = customer_metrics.select(["frequency", "monetary", "recency"]).to_numpy()
        
        if len(features) < 15:
            return {"status": "skipped", "reason": "عدد العملاء قليل جداً للتصنيف الذكي"}

        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(features)

        # 2. البحث عن الـ K المثالي (Elbow Method / Silhouette)
        best_k = 3
        best_score = -1
        
        # نجرب من 2 إلى 5 مجموعات
        for k in range(2, 6):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X_scaled)
            score = silhouette_score(X_scaled, labels)
            
            if score > best_score:
                best_score = score
                best_k = k
        
        # 3. التطبيق بالرقم الأفضل
        final_kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        labels = final_kmeans.fit_predict(X_scaled)

        # 4. التفسير البشري (Humanize Logic)
        customer_metrics = customer_metrics.with_columns(pl.Series(name="cluster", values=labels))
        
        cluster_stats = []
        for i in range(best_k):
            cluster_data = customer_metrics.filter(pl.col("cluster") == i)
            if cluster_data.height > 0:
                cluster_stats.append({
                    "cluster_id": i,
                    "avg_spend": cluster_data["monetary"].mean(),
                    "avg_freq": cluster_data["frequency"].mean(),
                    "count": cluster_data.height
                })

        # ترتيب المجموعات: الأغنى (VIP) أولاً
        cluster_stats.sort(key=lambda x: x["avg_spend"], reverse=True)
        
        # التسمية الديناميكية
        final_summary = {}
        titles = ["💎 VIP (النخبة)", "🌟 Gold (الذهبيون)", "👤 Silver (الأساسيون)", "📉 Bronze (الجدد/المترددون)", "💤 Dormant (الخاملون)"]
        
        for idx, stats in enumerate(cluster_stats):
            name = titles[idx] if idx < len(titles) else f"Group {idx}"
            final_summary[name] = {
                "avg_spend": round(stats["avg_spend"], 2),
                "avg_orders": round(stats["avg_freq"], 1),
                "customer_count": stats["count"]
            }

        return {
            "status": "success",
            "clusters": final_summary,
            "k_used": best_k,
            "insight": f"تم تقسيم العملاء بذكاء إلى {best_k} شرائح بناءً على سلوكهم."
        }

    def forecast_next_month(self) -> str:
        """
        Smart Forecasting: يستخدم Random Forest Regressor مع هندسة ميزات.
        يفهم: (نهاية الأسبوع، الرواتب، اتجاه الوقت).
        """
        if not self.is_sufficient: return "البيانات غير كافية."

        # 1. تجميع يومي
        daily = (
            self.df.group_by("order_date")
            .agg(pl.sum("amount_sar").alias("total"))
            .sort("order_date")
            .filter(pl.col("total") > 0)
        )
        
        if daily.height < 20: return "الفترة الزمنية قصيرة جداً للتنبؤ الدقيق."

        # 2. هندسة الميزات (The Magic Sauce) 🧪
        # نعلم الموديل ما هو "اليوم"
        pdf = daily.to_pandas()
        pdf["day_index"] = np.arange(len(pdf))
        pdf["day_of_week"] = pdf["order_date"].dt.dayofweek
        pdf["day_of_month"] = pdf["order_date"].dt.day
        pdf["month"] = pdf["order_date"].dt.month
        # ميزة قوية: هل هو ويكند؟ (جمعة/سبت في السعودية = 4, 5 أو 5, 6 حسب النظام)
        # لنفترض الجمعة والسبت (4 و 5 في بايثون الافتراضي)
        pdf["is_weekend"] = pdf["day_of_week"].isin([4, 5]).astype(int)
        # ميزة قوية: هل هو يوم راتب؟ (يوم 27 ± 1)
        pdf["is_payday"] = pdf["day_of_month"].isin([26, 27, 28]).astype(int)

        features = ["day_index", "day_of_week", "day_of_month", "is_weekend", "is_payday"]
        X = pdf[features]
        y = pdf["total"]

        # 3. التدريب (نستخدم Random Forest لأنه يلتقط الأنماط غير الخطية أفضل من Linear)
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X, y)

        # 4. التنبؤ للمستقبل (30 يوماً)
        last_day_index = pdf["day_index"].iloc[-1]
        last_date = pdf["order_date"].iloc[-1]
        
        future_dates = [last_date + pd.Timedelta(days=i) for i in range(1, 31)]
        future_data = []
        
        for i, date in enumerate(future_dates):
            future_data.append({
                "day_index": last_day_index + i + 1,
                "day_of_week": date.dayofweek,
                "day_of_month": date.day,
                "is_weekend": 1 if date.dayofweek in [4, 5] else 0,
                "is_payday": 1 if date.day in [26, 27, 28] else 0
            })
            
        X_future = pd.DataFrame(future_data)[features] # ترتيب الأعمدة مهم
        predictions = model.predict(X_future)
        
        total_forecast = sum(predictions)
        
        # 5. تحليل الاتجاه (مقارنة الشهر القادم بالشهر الماضي)
        last_30_days_sales = pdf["total"].tail(30).sum()
        if total_forecast > last_30_days_sales:
            trend = "صاعد 📈 (بسبب مواسم أو رواتب قادمة)"
        else:
            trend = "مستقر/هابط 📉"

        return f"التوقع الذكي: {total_forecast:,.0f} ريال ({trend}). الموديل أخذ في الاعتبار أيام الويكند والرواتب."

    def analyze_return_drivers(self) -> List[str]:
        # (نفس الكود السابق لأنه جيد، فقط تأكد من استخدام .len() بدلاً من .count())
        if "status" not in self.df.columns:
            return ["No status column"]

        df_ml = self.df.with_columns(
            pl.col("status").cast(pl.Utf8).str.contains(r"return|استرجاع|مسترجع").cast(pl.Int8).alias("is_returned")
        )

        if df_ml["is_returned"].sum() < 5:
            return ["عدد المرتجعات قليل جداً."]

        features = ["amount_sar", "product_name", "city", "month", "weekday"] # أضفنا weekday
        features = [f for f in features if f in df_ml.columns]
        
        pdf = df_ml.select(features + ["is_returned"]).to_pandas()
        
        # تنظيف سريع
        for col in pdf.columns:
            if pdf[col].dtype == 'object':
                pdf[col] = pdf[col].fillna("Unknown")
            else:
                pdf[col] = pdf[col].fillna(0)

        encoders = {}
        for col in ["product_name", "city"]:
            if col in pdf.columns:
                le = LabelEncoder()
                pdf[col] = le.fit_transform(pdf[col].astype(str))
                encoders[col] = le

        X = pdf[features]
        y = pdf["is_returned"]

        rf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5)
        rf.fit(X, y)

        importances = rf.feature_importances_
        indices = np.argsort(importances)[::-1]

        insights = []
        for i in range(min(3, len(features))):
            idx = indices[i]
            feature = features[idx]
            score = importances[idx]
            
            if score < 0.1: continue 

            explanation = f"العامل #{i+1}: {feature} (الأهمية: {int(score*100)}%)"
            
            # Drill-down logic
            if feature in ["city", "product_name"]:
                bad_val = (
                    df_ml.filter(pl.col("is_returned") == 1)
                    .group_by(feature)
                    .len() # ✅ التعديل الجديد
                    .sort("len", descending=True)
                    .head(1)
                )
                if bad_val.height > 0:
                    explanation += f" -> ركز على: {bad_val[0,0]}"
            
            insights.append(explanation)

        return insights if insights else ["لا يوجد نمط واضح."]