import json
import logging
from langchain_core.messages import SystemMessage
from src.graph.state import AgentState
from src.tools.data_loader import DataLoader
# 👇 الآن نستورد الأداتين معاً
from src.tools.forensics import StatisticalForensics
from src.tools.ml_engine import MLEngine

logger = logging.getLogger(__name__)

def analyst_node(state: AgentState):
    """
    Analyst Node: The Grand Orchestrator.
    يدير التحليل الإحصائي (Forensics) وتحليل الذكاء الاصطناعي (ML) معاً.
    """
    logger.info("⚙️ Analyst Node Started")
    
    file_path = state.get("file_path")
    if not file_path:
        return {"messages": [SystemMessage(content="No file found.")]}

    try:
        # 1. التجهيز (Infrastructure)
        loader = DataLoader(file_path)
        df = loader.load_and_clean()
        
        # ---------------------------------------------------
        # 2. المسار الأول: التحقيق الجنائي (Forensics)
        # ---------------------------------------------------
        forensics = StatisticalForensics(df)
        benford_res = forensics.check_benfords_law("amount_sar")
        outliers_res = forensics.detect_outliers_iqr("amount_sar")
        
        integrity_status = "Clean"
        warning_msg = "البيانات تبدو طبيعية."
        
        if benford_res["status"] == "Suspicious":
            integrity_status = "Suspicious (Benford)"
            warning_msg = f"تحذير: {benford_res['details']}"
        elif outliers_res["outliers_count"] > (df.height * 0.15):
            integrity_status = "Noisy"
            warning_msg = "يوجد عدد كبير من القيم الشاذة."

        # ---------------------------------------------------
        # 3. المسار الثاني: ذكاء الآلة (Machine Learning)
        # ---------------------------------------------------
        ml = MLEngine(df)
        
        # تشغيل الخوارزميات (مع حماية الأخطاء لكل وحدة)
        clusters_res = ml.segment_customers()
        return_drivers = ml.analyze_return_drivers()
        forecast_res = ml.forecast_next_month()

        # ---------------------------------------------------
        # 4. التجميع (Reporting Layer)
        # ---------------------------------------------------
        analysis_report = {
            "DATA_HEALTH": {
                "Status": integrity_status,
                "Warning": warning_msg,
                "Outliers": outliers_res["outliers_count"]
            },
            "FINANCIALS": {
                "Total_Sales": df["amount_sar"].sum(),
                "Net_Profit_Estimate": df["amount_sar"].sum() * 0.30, # تقديري
                "Forecast_Next_Month": forecast_res
            },
            "CUSTOMER_INSIGHTS": {
                "Segments": clusters_res.get("clusters", "Skipped"),
                "VIP_Insight": clusters_res.get("insight", "")
            },
            "OPERATIONS": {
                "Return_Drivers": return_drivers
            }
        }

        # تحويل لـ JSON
        report_text = json.dumps(analysis_report, ensure_ascii=False, indent=2)

        # رسالة النظام للمستشار (Context Injection)
        # نعطيه "الزبدة" عشان لا يضيع في التفاصيل
        system_note = f"""
        --- FINAL ANALYST REPORT ---
        
        🚨 **Data Check**: {integrity_status}
        📉 **Forecast**: {forecast_res}
        
        🧩 **Customer Segments**:
        {json.dumps(clusters_res.get('clusters', {}), ensure_ascii=False)}
        
        🔍 **Why Returns Happen?**:
        {return_drivers}
        
        💡 **Full Data (JSON)**:
        {report_text}
        """

        return {
            "data_analyzed": True,
            "analysis_report": analysis_report,
            "messages": [SystemMessage(content=system_note)]
        }

    except Exception as e:
        logger.error(f"❌ Analyst Node Failed: {e}", exc_info=True)
        return {
            "error": str(e),
            "messages": [SystemMessage(content="حدث خطأ فني أثناء التحليل الشامل.")]
        }