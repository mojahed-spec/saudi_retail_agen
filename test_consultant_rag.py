from src.graph.nodes.consultant import consultant_node
from langchain_core.messages import HumanMessage

# سؤال يتطلب معرفة من الكتب (مثلاً عن القماش أو التقرير)
# غيّر هذا السؤال بناءً على محتوى الـ PDF الذي حولته لـ TXT
test_question = "العملاء يشتكون من الكتان، وش الحل؟"

# محاكاة الحالة (State)
fake_state = {
    "messages": [HumanMessage(content=test_question)]
}

print("⏳ جاري استشارة الوكيل...")
response = consultant_node(fake_state)

print("\n--- رد المستشار ---")
print(response["messages"][0].content)