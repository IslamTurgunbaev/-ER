import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime


QUESTIONS_FILE = "questions.csv"
RESULTS_FILE = "results.csv"


def calculate_grade(percent):
    try:
        percent = float(percent)
    except (TypeError, ValueError):
        raise ValueError("Процент должен быть числом")
    if percent >= 90:
        return 5
    if percent >= 75:
        return 4
    if percent >= 50:
        return 3
    return 2


class TestingApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система тестирования студентов")
        self.geometry("1000x720")
        self.minsize(900, 650)

        self.questions = []
        self.results = []
        self.current_question = 0
        self.student_answers = {}
        self.timer_seconds = 600
        self.timer_job = None
        self.test_active = False
        self.student_data = {}

        self.load_data()
        self.create_widgets()
        self.apply_role_permissions()
        self.refresh_question_table()
        self.refresh_results_table()

    def create_widgets(self):
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Label(top, text="Роль:", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.role_var = tk.StringVar(value="Студент")
        role_combo = ttk.Combobox(
            top, textvariable=self.role_var, values=["Студент", "Преподаватель"],
            state="readonly", width=18
        )
        role_combo.pack(side="left", padx=5)
        role_combo.bind("<<ComboboxSelected>>", lambda e: self.apply_role_permissions())

        ttk.Label(top, text="Текущий режим").pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.student_tab = ttk.Frame(self.notebook)
        self.teacher_tab = ttk.Frame(self.notebook)
        self.results_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.student_tab, text="Студент")
        self.notebook.add(self.teacher_tab, text="Преподаватель")
        self.notebook.add(self.results_tab, text="Результаты")

        self.create_student_interface()
        self.create_teacher_interface()
        self.create_results_interface()

    def apply_role_permissions(self):
        role = self.role_var.get()
        if role == "Преподаватель":
            self.notebook.select(self.teacher_tab)
        else:
            self.notebook.select(self.student_tab)

        state = "normal" if role == "Преподаватель" else "disabled"
        for widget_name in (
            "_question_table", "_question_text", "_option1", "_option2",
            "_option3", "_option4", "_correct", "_points",
            "_add_button", "_edit_button", "_delete_button", "_clear_button"
        ):
            widget = getattr(self, widget_name, None)
            if widget is not None:
                try:
                    widget.configure(state=state)
                except tk.TclError:
                    pass

    def create_student_interface(self):
        left = ttk.LabelFrame(self.student_tab, text="Регистрация", padding=10)
        left.pack(side="left", fill="y", padx=10, pady=10)

        labels = ("Ф.И.О.", "Группа", "Дисциплина")
        self.registration_entries = {}
        for index, label in enumerate(labels):
            ttk.Label(left, text=label).grid(row=index, column=0, sticky="w", pady=5)
            entry = ttk.Entry(left, width=28)
            entry.grid(row=index, column=1, pady=5)
            self.registration_entries[label] = entry

        ttk.Label(left, text="Дата тестирования").grid(row=3, column=0, sticky="w", pady=5)
        self.date_entry = ttk.Entry(left, width=28)
        self.date_entry.insert(0, datetime.now().strftime("%d.%m.%Y"))
        self.date_entry.grid(row=3, column=1, pady=5)

        ttk.Label(left, text="Время теста (мин.)").grid(row=4, column=0, sticky="w", pady=5)
        self.minutes_var = tk.StringVar(value="10")
        self.minutes_entry = ttk.Entry(left, textvariable=self.minutes_var, width=28)
        self.minutes_entry.grid(row=4, column=1, pady=5)

        self.start_button = ttk.Button(left, text="Начать тест", command=self.start_test)
        self.start_button.grid(row=5, column=0, columnspan=2, pady=10, sticky="ew")

        right = ttk.LabelFrame(self.student_tab, text="Вопрос", padding=10)
        right.pack(side="left", fill="both", expand=True, padx=(0, 10), pady=10)

        self.question_info_var = tk.StringVar(value="Вопросов нет")
        ttk.Label(right, textvariable=self.question_info_var, font=("Segoe UI", 10, "bold")).pack(anchor="w")

        self.question_text_var = tk.StringVar(value="Зарегистрируйтесь и начните тест.")
        ttk.Label(right, textvariable=self.question_text_var, wraplength=600,
                  justify="left", font=("Segoe UI", 11)).pack(fill="x", pady=15)

        self.answer_var = tk.IntVar(value=0)
        self.answer_buttons = []
        for number in range(1, 5):
            button = ttk.Radiobutton(right, text="", value=number,
                                     variable=self.answer_var,
                                     command=self.save_selected_answer)
            button.pack(anchor="w", pady=4)
            self.answer_buttons.append(button)

        progress_frame = ttk.Frame(right)
        progress_frame.pack(fill="x", pady=(15, 5))
        self.progress = ttk.Progressbar(progress_frame, length=500, mode="determinate")
        self.progress.pack(side="left", fill="x", expand=True)
        self.timer_var = tk.StringVar(value="Время: 00:00")
        ttk.Label(progress_frame, textvariable=self.timer_var).pack(side="right", padx=10)

        nav = ttk.Frame(right)
        nav.pack(pady=10)
        self.previous_button = ttk.Button(nav, text="Предыдущий вопрос", command=self.previous_question)
        self.previous_button.pack(side="left", padx=5)
        self.next_button = ttk.Button(nav, text="Следующий вопрос", command=self.next_question)
        self.next_button.pack(side="left", padx=5)
        self.finish_button = ttk.Button(nav, text="Завершить тест", command=self.finish_test)
        self.finish_button.pack(side="left", padx=5)

        self.set_test_controls("disabled")

    def create_teacher_interface(self):
        pane = ttk.Panedwindow(self.teacher_tab, orient="horizontal")
        pane.pack(fill="both", expand=True, padx=10, pady=10)

        table_frame = ttk.Frame(pane)
        pane.add(table_frame, weight=3)

        columns = ("text", "correct", "points")
        self._question_table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=16
        )
        self._question_table.heading("text", text="Текст вопроса")
        self._question_table.heading("correct", text="Правильный")
        self._question_table.heading("points", text="Баллы")
        self._question_table.column("text", width=420)
        self._question_table.column("correct", width=90, anchor="center")
        self._question_table.column("points", width=70, anchor="center")
        question_scroll = ttk.Scrollbar(table_frame, orient="vertical",
                                        command=self._question_table.yview)
        self._question_table.configure(yscrollcommand=question_scroll.set)
        self._question_table.pack(side="left", fill="both", expand=True)
        question_scroll.pack(side="right", fill="y")
        self._question_table.bind("<<TreeviewSelect>>", self.load_selected_question)

        form = ttk.LabelFrame(pane, text="Редактор вопроса", padding=10)
        pane.add(form, weight=2)
        ttk.Label(form, text="Текст вопроса").grid(row=0, column=0, sticky="w")
        self._question_text = tk.Text(form, width=38, height=5)
        self._question_text.grid(row=1, column=0, columnspan=2, pady=5)

        self.option_entries = []
        for number in range(1, 5):
            ttk.Label(form, text=f"Вариант {number}").grid(
                row=1 + number, column=0, sticky="w", pady=3
            )
            entry = ttk.Entry(form, width=35)
            entry.grid(row=1 + number, column=1, pady=3)
            setattr(self, f"_option{number}", entry)
            self.option_entries.append(entry)

        ttk.Label(form, text="Правильный ответ (1-4)").grid(row=6, column=0, sticky="w", pady=3)
        self._correct = ttk.Spinbox(form, from_=1, to=4, width=33)
        self._correct.grid(row=6, column=1, pady=3)

        ttk.Label(form, text="Баллы").grid(row=7, column=0, sticky="w", pady=3)
        self._points = ttk.Spinbox(form, from_=1, to=100, width=33)
        self._points.grid(row=7, column=1, pady=3)

        buttons = ttk.Frame(form)
        buttons.grid(row=8, column=0, columnspan=2, pady=10)
        self._add_button = ttk.Button(buttons, text="Создать", command=self.create_question)
        self._add_button.pack(side="left", padx=3)
        self._edit_button = ttk.Button(buttons, text="Изменить", command=self.edit_question)
        self._edit_button.pack(side="left", padx=3)
        self._delete_button = ttk.Button(buttons, text="Удалить", command=self.delete_question)
        self._delete_button.pack(side="left", padx=3)
        self._clear_button = ttk.Button(buttons, text="Очистить", command=self.clear_question_form)
        self._clear_button.pack(side="left", padx=3)

    def create_results_interface(self):
        filter_frame = ttk.Frame(self.results_tab, padding=10)
        filter_frame.pack(fill="x")

        ttk.Label(filter_frame, text="Ф.И.О./группа").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(filter_frame, textvariable=self.search_var, width=25).grid(
            row=0, column=1, padx=5
        )

        ttk.Label(filter_frame, text="Дисциплина").grid(row=0, column=2, sticky="w")
        self.filter_discipline_var = tk.StringVar()
        self.discipline_filter = ttk.Combobox(
            filter_frame, textvariable=self.filter_discipline_var,
            values=[""], state="readonly", width=18
        )
        self.discipline_filter.grid(row=0, column=3, padx=5)

        ttk.Label(filter_frame, text="Оценка").grid(row=0, column=4, sticky="w")
        self.filter_grade_var = tk.StringVar()
        self.grade_filter = ttk.Combobox(
            filter_frame, textvariable=self.filter_grade_var,
            values=["", "5", "4", "3", "2"], state="readonly", width=8
        )
        self.grade_filter.grid(row=0, column=5, padx=5)

        ttk.Button(filter_frame, text="Поиск", command=self.refresh_results_table).grid(
            row=0, column=6, padx=5
        )
        ttk.Button(filter_frame, text="Сбросить", command=self.reset_result_filters).grid(
            row=0, column=7
        )

        table_frame = ttk.Frame(self.results_tab)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        columns = ("fullname", "group", "discipline", "correct", "percent", "grade", "date")
        self.results_table = ttk.Treeview(table_frame, columns=columns, show="headings")
        headings = (
            "Ф.И.О.", "Группа", "Дисциплина", "Правильные ответы",
            "Процент", "Оценка", "Дата"
        )
        widths = (180, 100, 150, 130, 90, 80, 110)
        for column, heading, width in zip(columns, headings, widths):
            self.results_table.heading(column, text=heading,
                                       command=lambda c=column: self.sort_results(c))
            self.results_table.column(column, width=width, anchor="w")

        self.results_scroll = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.results_table.yview
        )
        self.results_table.configure(yscrollcommand=self.results_scroll.set)
        self.results_table.pack(side="left", fill="both", expand=True)
        self.results_scroll.pack(side="right", fill="y")

        self.sort_reverse = False

    def ensure_question_fields(self, question):
        for key in ("text", "option1", "option2", "option3", "option4", "correct", "points"):
            question.setdefault(key, "")
        return question

    def load_data(self):
        self.questions = []
        if os.path.exists(QUESTIONS_FILE):
            try:
                with open(QUESTIONS_FILE, "r", encoding="utf-8-sig", newline="") as file:
                    reader = csv.DictReader(file)
                    for index, row in enumerate(reader, start=1):
                        try:
                            question = {
                                "id": int(row.get("id", index)),
                                "text": row.get("text", "").strip(),
                                "option1": row.get("option1", "").strip(),
                                "option2": row.get("option2", "").strip(),
                                "option3": row.get("option3", "").strip(),
                                "option4": row.get("option4", "").strip(),
                                "correct": int(row.get("correct", "1")),
                                "points": int(row.get("points", "1")),
                            }
                            if not question["text"]:
                                continue
                            self.questions.append(question)
                        except (TypeError, ValueError):
                            messagebox.showwarning(
                                "Ошибка данных",
                                f"Вопрос №{index} пропущен из-за неверного формата."
                            )
            except (OSError, csv.Error) as error:
                messagebox.showerror("Ошибка чтения", f"Не удалось загрузить вопросы:\n{error}")

        if not self.questions:
            self.questions = [
                {
                    "id": 1,
                    "text": "Какой язык используется для создания графического интерфейса в этом приложении?",
                    "option1": "Python", "option2": "Java", "option3": "C++", "option4": "PHP",
                    "correct": 1, "points": 1
                },
                {
                    "id": 2,
                    "text": "Какая библиотека используется для построения графического интерфейса?",
                    "option1": "Pandas", "option2": "Tkinter", "option3": "NumPy", "option4": "Matplotlib",
                    "correct": 2, "points": 1
                },
                {
                    "id": 3,
                    "text": "Какой виджет показывает несколько вариантов выбора?",
                    "option1": "Radiobutton", "option2": "Entry", "option3": "Progressbar", "option4": "Label",
                    "correct": 1, "points": 1
                },
            ]
            self.save_questions(show_errors=False)

        self.results = []
        if os.path.exists(RESULTS_FILE):
            try:
                with open(RESULTS_FILE, "r", encoding="utf-8-sig", newline="") as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        try:
                            result = {
                                "fullname": row.get("fullname", "").strip(),
                                "group": row.get("group", "").strip(),
                                "discipline": row.get("discipline", "").strip(),
                                "correct": int(row.get("correct", "0")),
                                "percent": float(row.get("percent", "0")),
                                "grade": int(row.get("grade", "2")),
                                "date": row.get("date", "").strip(),
                            }
                            self.results.append(result)
                        except (TypeError, ValueError):
                            continue
            except (OSError, csv.Error) as error:
                messagebox.showerror("Ошибка чтения", f"Не удалось загрузить результаты:\n{error}")

    def save_questions(self, show_errors=True):
        try:
            with open(QUESTIONS_FILE, "w", encoding="utf-8-sig", newline="") as file:
                fieldnames = ["id", "text", "option1", "option2", "option3", "option4", "correct", "points"]
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.questions)
            return True
        except (OSError, csv.Error) as error:
            if show_errors:
                messagebox.showerror("Ошибка записи", f"Не удалось сохранить вопросы:\n{error}")
            return False

    def save_results(self):
        try:
            with open(RESULTS_FILE, "w", encoding="utf-8-sig", newline="") as file:
                fieldnames = ["fullname", "group", "discipline", "correct", "percent", "grade", "date"]
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(self.results)
            return True
        except (OSError, csv.Error) as error:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить результаты:\n{error}")
            return False

    def refresh_question_table(self):
        if not hasattr(self, "_question_table"):
            return
        for item in self._question_table.get_children():
            self._question_table.delete(item)
        for question in self.questions:
            self._question_table.insert(
                "", "end", iid=str(question["id"]),
                values=(question["text"], question["correct"], question["points"])
            )

    def clear_question_form(self):
        self._question_text.delete("1.0", "end")
        for entry in self.option_entries:
            entry.delete(0, "end")
        self._correct.set("1")
        self._points.set("1")

    def read_question_form(self):
        text = self._question_text.get("1.0", "end").strip()
        options = [entry.get().strip() for entry in self.option_entries]
        if not text:
            raise ValueError("Введите текст вопроса.")
        if any(not option for option in options):
            raise ValueError("Заполните все четыре варианта ответа.")
        try:
            correct = int(self._correct.get())
            points = int(self._points.get())
        except ValueError:
            raise ValueError("Правильный ответ и баллы должны быть целыми числами.")
        if correct not in (1, 2, 3, 4):
            raise ValueError("Номер правильного ответа должен быть от 1 до 4.")
        if points <= 0:
            raise ValueError("Количество баллов должно быть больше нуля.")
        return text, options, correct, points

    def create_question(self):
        if self.role_var.get() != "Преподаватель":
            messagebox.showwarning("Доступ запрещён", "Редактировать вопросы может только преподаватель.")
            return
        try:
            text, options, correct, points = self.read_question_form()
        except ValueError as error:
            messagebox.showwarning("Неверные данные", str(error))
            return
        next_id = max((q["id"] for q in self.questions), default=0) + 1
        question = {
            "id": next_id, "text": text,
            "option1": options[0], "option2": options[1],
            "option3": options[2], "option4": options[3],
            "correct": correct, "points": points
        }
        self.questions.append(question)
        if self.save_questions():
            self.refresh_question_table()
            self.clear_question_form()

    def load_selected_question(self, event=None):
        selection = self._question_table.selection()
        if not selection:
            return
        question_id = int(selection[0])
        question = next((q for q in self.questions if q["id"] == question_id), None)
        if question is None:
            return
        self._question_text.delete("1.0", "end")
        self._question_text.insert("1.0", question["text"])
        for number, entry in enumerate(self.option_entries, start=1):
            entry.delete(0, "end")
            entry.insert(0, question[f"option{number}"])
        self._correct.set(str(question["correct"]))
        self._points.set(str(question["points"]))

    def edit_question(self):
        if self.role_var.get() != "Преподаватель":
            messagebox.showwarning("Доступ запрещён", "Редактировать вопросы может только преподаватель.")
            return
        selection = self._question_table.selection()
        if not selection:
            messagebox.showwarning("Вопрос не выбран", "Выберите вопрос для изменения.")
            return
        try:
            text, options, correct, points = self.read_question_form()
        except ValueError as error:
            messagebox.showwarning("Неверные данные", str(error))
            return
        question_id = int(selection[0])
        for question in self.questions:
            if question["id"] == question_id:
                question.update({
                    "text": text, "option1": options[0], "option2": options[1],
                    "option3": options[2], "option4": options[3],
                    "correct": correct, "points": points
                })
                break
        if self.save_questions():
            self.refresh_question_table()

    def delete_question(self):
        if self.role_var.get() != "Преподаватель":
            messagebox.showwarning("Доступ запрещён", "Удалять вопросы может только преподаватель.")
            return
        selection = self._question_table.selection()
        if not selection:
            messagebox.showwarning("Вопрос не выбран", "Выберите вопрос для удаления.")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить выбранный вопрос?"):
            return
        question_id = int(selection[0])
        self.questions = [q for q in self.questions if q["id"] != question_id]
        if self.save_questions():
            self.refresh_question_table()
            self.clear_question_form()

    def set_test_controls(self, state):
        for widget in (
            self.previous_button, self.next_button, self.finish_button,
            *self.answer_buttons
        ):
            widget.configure(state=state)
        if state == "disabled":
            self.minutes_entry.configure(state="normal")
            self.start_button.configure(state="normal")
            for entry in self.registration_entries.values():
                entry.configure(state="normal")
            self.date_entry.configure(state="normal")
        else:
            self.minutes_entry.configure(state="disabled")
            self.start_button.configure(state="disabled")
            for entry in self.registration_entries.values():
                entry.configure(state="disabled")
            self.date_entry.configure(state="disabled")

    def start_test(self):
        if self.test_active:
            return
        if not self.questions:
            messagebox.showwarning("Нет вопросов", "Банк вопросов пуст.")
            return
        values = {label: entry.get().strip()
                  for label, entry in self.registration_entries.items()}
        date = self.date_entry.get().strip()
        if not values["Ф.И.О."] or not values["Группа"] or not values["Дисциплина"] or not date:
            messagebox.showwarning("Заполните поля", "Ф.И.О., группа, дисциплина и дата обязательны.")
            return
        try:
            datetime.strptime(date, "%d.%m.%Y")
            minutes = int(self.minutes_var.get())
        except (ValueError, TypeError):
            messagebox.showwarning("Неверные данные",
                                   "Укажите дату в формате ДД.ММ.ГГГГ и целое число минут.")
            return
        if minutes <= 0 or minutes > 300:
            messagebox.showwarning("Неверное время", "Время теста должно быть от 1 до 300 минут.")
            return

        self.student_data = {
            "Ф.И.О.": values["Ф.И.О."],
            "Группа": values["Группа"],
            "Дисциплина": values["Дисциплина"],
            "Дата": date,
        }
        self.current_question = 0
        self.student_answers = {}
        self.answer_var.set(0)
        self.timer_seconds = minutes * 60
        self.test_active = True
        self.set_test_controls("normal")
        self.display_question()
        self.update_timer()

    def display_question(self):
        question = self.questions[self.current_question]
        total = len(self.questions)
        number = self.current_question + 1
        self.question_info_var.set(f"Вопрос {number} из {total}")
        self.question_text_var.set(question["text"])
        for index, button in enumerate(self.answer_buttons, start=1):
            button.configure(text=question[f"option{index}"])
        self.answer_var.set(self.student_answers.get(self.current_question, 0))
        self.progress["maximum"] = total
        self.progress["value"] = number
        self.previous_button.configure(
            state="normal" if self.current_question > 0 else "disabled"
        )

    def save_selected_answer(self):
        if self.test_active:
            value = self.answer_var.get()
            if value:
                self.student_answers[self.current_question] = value

    def previous_question(self):
        self.save_selected_answer()
        if self.current_question > 0:
            self.current_question -= 1
            self.display_question()

    def next_question(self):
        self.save_selected_answer()
        if self.current_question < len(self.questions) - 1:
            self.current_question += 1
            self.display_question()

    def update_timer(self):
        if not self.test_active:
            return
        minutes, seconds = divmod(self.timer_seconds, 60)
        self.timer_var.set(f"Время: {minutes:02d}:{seconds:02d}")
        if self.timer_seconds <= 0:
            messagebox.showinfo("Время истекло", "Время теста завершилось. Результат будет сохранён.")
            self.finish_test(force=True)
            return
        self.timer_seconds -= 1
        self.timer_job = self.after(1000, self.update_timer)

    def finish_test(self, force=False):
        if not self.test_active:
            return
        self.save_selected_answer()
        unanswered = len(self.questions) - len(self.student_answers)
        if unanswered > 0 and not force:
            if not messagebox.askyesno(
                "Есть вопросы без ответа",
                f"Остались вопросы без ответа: {unanswered}. Завершить тест?"
            ):
                return

        if self.timer_job is not None:
            self.after_cancel(self.timer_job)
            self.timer_job = None
        self.test_active = False

        correct_count = 0
        earned_points = 0
        total_points = 0
        for index, question in enumerate(self.questions):
            total_points += int(question["points"])
            if self.student_answers.get(index) == int(question["correct"]):
                correct_count += 1
                earned_points += int(question["points"])
        percent = round((earned_points / total_points * 100), 2) if total_points else 0.0
        grade = calculate_grade(percent)

        result = {
            "fullname": self.student_data["Ф.И.О."],
            "group": self.student_data["Группа"],
            "discipline": self.student_data["Дисциплина"],
            "correct": correct_count,
            "percent": percent,
            "grade": grade,
            "date": self.student_data["Дата"],
        }
        self.results.append(result)
        self.save_results()
        self.refresh_results_table()
        self.set_test_controls("disabled")
        self.show_result(result, earned_points, total_points)
        self.question_info_var.set("Тест завершён")
        self.timer_var.set("Время: 00:00")

    def show_result(self, result, earned_points, total_points):
        window = tk.Toplevel(self)
        window.title("Результат тестирования")
        window.geometry("480x380")
        window.resizable(False, False)
        window.transient(self)
        window.grab_set()

        frame = ttk.Frame(window, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Результат тестирования",
                  font=("Segoe UI", 14, "bold")).pack(pady=(0, 15))

        wrong_count = len(self.questions) - int(result["correct"])
        details = (
            f"Ф.И.О.: {result['fullname']}\n"
            f"Группа: {result['group']}\n"
            f"Дисциплина: {result['discipline']}\n"
            f"Правильных ответов: {result['correct']}\n"
            f"Неправильных ответов: {wrong_count}\n"
            f"Баллы: {earned_points} из {total_points}\n"
            f"Процент выполнения: {result['percent']}%\n"
            f"Оценка: {result['grade']}"
        )
        ttk.Label(frame, text=details, justify="left",
                  font=("Segoe UI", 11)).pack(anchor="w")
        ttk.Button(frame, text="Закрыть", command=window.destroy).pack(pady=20)

    def refresh_results_table(self):
        for item in self.results_table.get_children():
            self.results_table.delete(item)

        disciplines = sorted({r["discipline"] for r in self.results if r["discipline"]})
        self.discipline_filter.configure(values=[""] + disciplines)

        search = self.search_var.get().strip().lower()
        discipline = self.filter_discipline_var.get()
        grade = self.filter_grade_var.get()

        for result in self.results:
            if search and search not in result["fullname"].lower() and search not in result["group"].lower():
                continue
            if discipline and result["discipline"] != discipline:
                continue
            if grade and str(result["grade"]) != grade:
                continue
            self.results_table.insert("", "end", values=(
                result["fullname"], result["group"], result["discipline"],
                result["correct"], f"{result['percent']:.2f}",
                result["grade"], result["date"]
            ))

    def reset_result_filters(self):
        self.search_var.set("")
        self.filter_discipline_var.set("")
        self.filter_grade_var.set("")
        self.refresh_results_table()

    def sort_results(self, column):
        if column not in ("percent", "date"):
            return
        key = "percent" if column == "percent" else "date"
        if key == "date":
            def sort_key(item):
                try:
                    return datetime.strptime(item["date"], "%d.%m.%Y")
                except (TypeError, ValueError):
                    return datetime.min
        else:
            sort_key = lambda item: item["percent"]
        self.sort_reverse = not self.sort_reverse
        self.results.sort(key=sort_key, reverse=self.sort_reverse)
        self.refresh_results_table()


if __name__ == "__main__":
    app = TestingApp()
    app.mainloop()
