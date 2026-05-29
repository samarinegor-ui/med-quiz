import streamlit as st
import random
import os
import re

def load_questions_from_file():
    """Автоматически читает файл вопросов, который лежит на сервере"""
    file_path = "questions.txt"
    
    # Проверяем, существует ли файл на сервере
    if not os.path.exists(file_path):
        return []
        
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            full_text = f.read()
            
        questions = []
        current_q = None
        lines = full_text.split('\n')
        
        for line in lines:
            txt = line.strip()
            if not txt:
                continue
                
            if txt.lower().startswith(('тема', 'раздел', 'глава', 'тесты', 'итоговый')):
                continue
                
            clean_line = txt.replace('\t', ' ').replace('\xa0', ' ').strip()
            clean_line = re.sub(r'\s+', ' ', clean_line)
            
            # 1. Если строка начинается с цифры и точки — это ВОПРОС
            if re.match(r'^\d+\.', clean_line):
                if current_q and current_q["options"] and current_q["correct"] is not None:
                    questions.append(current_q)
                
                q_text = re.sub(r'^\d+\.\s*', '', clean_line).strip()
                current_q = {"question": q_text, "options": [], "correct": None}
                
            # 2. Если строка начинается с цифры и скобки — это ОТВЕТ
            elif re.match(r'^\d+\)', clean_line) and current_q:
                is_correct = '+' in line or '+' in clean_line
                
                clean_opt = re.sub(r'^\d+\)[\s\+]*', '', clean_line).strip()
                clean_opt = clean_opt.replace('+', '').strip()
                
                if clean_opt:
                    current_q["options"].append(clean_opt)
                    if is_correct:
                        current_q["correct"] = clean_opt
                        
        if current_q and current_q["options"] and current_q["correct"] is not None:
            questions.append(current_q)
            
        return questions
    except Exception:
        return []

# Настройка веб-интерфейса
st.set_page_config(page_title="Медицинский Тренажер", layout="centered")
st.title("🏥 Онлайн-тестирование (Аккредитация)")

# Инициализируем базу вопросов в сессии
if "selected_questions" not in st.session_state:
    st.session_state.selected_questions = None

if st.session_state.selected_questions is None:
    all_questions = load_questions_from_file()
    
    if not all_questions:
        st.error("❌ Ошибка: Файл базы данных `questions.txt` не найден на сервере или пуст.")
        st.stop()
        
    # Случайно выбираем 80 вопросов из загруженной базы
    if len(all_questions) >= 80:
        st.session_state.selected_questions = random.sample(all_questions, 80)
    else:
        random.shuffle(all_questions)
        st.session_state.selected_questions = all_questions
        st.warning(f"В базе найдено всего {len(all_questions)} вопросов. Загружен весь список.")

# Вывод теста
questions = st.session_state.selected_questions
st.success(f"📋 Тест сформирован! В текущем варианте: {len(questions)} случайных вопросов.")

if "submitted" not in st.session_state:
    st.session_state.submitted = False

with st.form("quiz_form"):
    user_answers = {}
    for i, q in enumerate(questions):
        st.markdown(f"**Вопрос {i+1}.** {q['question']}")
        
        display_options = [f"{idx+1}) {opt}" for idx, opt in enumerate(q["options"])]
        options_mapping = {f"{idx+1}) {opt}": opt for idx, opt in enumerate(q["options"])}
        
        selected_display = st.radio(
            "Варианты:", 
            display_options, 
            key=f"q_{i}",
            index=None,
            label_visibility="collapsed",
            disabled=st.session_state.submitted
        )
        user_answers[i] = options_mapping[selected_display] if selected_display else None
        st.markdown("---")
        
    submit = st.form_submit_button("Сдать тест и проверить результаты")
    
if submit or st.session_state.submitted:
    st.session_state.submitted = True
    score = 0
    unanswered = 0
    
    for i, q in enumerate(questions):
        if user_answers[i] is None:
            unanswered += 1
        elif user_answers[i] == q["correct"]:
            score += 1
            
    if unanswered > 0 and submit:
        st.warning(f"⚠️ Вы оставили без ответа {unanswered} вопр.!")
        
    percent = round((score / len(questions)) * 100, 1)
    st.metric(label="Ваш результат", value=f"{score} из {len(questions)}", delta=f"{percent}%")
    
    if percent >= 70:
        st.success("🎉 Поздравляем! Порог аккредитации успешно пройден.")
    else:
        st.error("❌ Тест не сдан. Попробуйте еще раз.")
        
    st.subheader("📝 Подробный разбор результатов:")
    for i, q in enumerate(questions):
        st.markdown(f"**Вопрос {i+1}:** {q['question']}")
        st.write(f"Ваш выбор: {user_answers[i] if user_answers[i] else 'Не выбрано'}")
        if user_answers[i] == q["correct"]:
            st.markdown("🟢 **Правильно!**")
        else:
            st.markdown(f"🔴 **Ошибка.** Правильный ответ: `{q['correct']}`")
        st.markdown("---")
        
    if st.button("🔄 Получить другой случайный вариант (80 вопросов)"):
        st.session_state.selected_questions = None
        st.session_state.submitted = False
        st.rerun()
