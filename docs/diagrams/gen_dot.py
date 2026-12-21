"""Генерує діаграму класів (з кольоровим маркуванням GoF-патернів) та Use Case у форматі Graphviz."""
import html

PAT = {  # колір кластера, колір класу
    "Singleton": ("#FCE7F3", "#F9A8D4"),
    "Factory Method": ("#F5EBDD", "#D6B48A"),
    "Builder": ("#FFEDD5", "#FDBA74"),
    "Composite": ("#CCFBF1", "#5EEAD4"),
    "Strategy": ("#DBEAFE", "#93C5FD"),
    "Observer": ("#DCFCE7", "#86EFAC"),
    "State": ("#EDE9FE", "#C4B5FD"),
    "Template Method": ("#FEF9C3", "#FDE68A"),
    "Proxy": ("#F3F4F6", "#D1D5DB"),
    "Facade": ("#FEE2E2", "#FCA5A5"),
    None: ("#F8FAFC", "#FFFFFF"),
}


def node(name, members=(), stereo=None, color="#FFFFFF", abstract=False):
    title = html.escape(name)
    title = f"<I>{title}</I>" if abstract else f"<B>{title}</B>"
    st = f'<TR><TD BORDER="0"><FONT POINT-SIZE="10">«{html.escape(stereo)}»</FONT></TD></TR>' if stereo else ""
    rows = "".join(f'<TR><TD ALIGN="LEFT" BORDER="0"><FONT POINT-SIZE="10">{html.escape(m)}</FONT></TD></TR>' for m in members)
    body = f'<TR><TD BORDER="1" SIDES="T" CELLPADDING="3"><TABLE BORDER="0" CELLSPACING="0" CELLPADDING="1">{rows}</TABLE></TD></TR>' if members else ""
    label = f'<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" BGCOLOR="{color}">{st}<TR><TD>{title}</TD></TR>{body}</TABLE>>'
    key = name.replace("<", "").replace(">", "").replace(" ", "_")
    return f'  "{key}" [label={label}];'


CLUSTERS = {
    "Модель предметної області (ORM, SQLAlchemy)": (None, [
        ("User", ["id, email, full_name, role", "password_hash, is_active"]),
        ("Category", ["id, name, slug"]),
        ("Course", ["id, title, level, price, status"]),
        ("Module", ["id, title, position"]),
        ("Lesson", ["id, title, kind, content", "video_url, duration_min, is_preview"]),
        ("Question", ["id, text, qtype, points"]),
        ("AnswerOption", ["text, is_correct"]),
        ("Enrollment", ["status, price_paid", "enrolled_at, completed_at"]),
        ("LessonProgress", ["completed_at"]),
        ("TestAttempt", ["score, max_score, passed", "status, answers, details"]),
        ("Certificate", ["number, final_score, issued_at"]),
        ("Review", ["rating, comment"]),
        ("Payment", ["amount, original_amount, strategy"]),
        ("PromoCode", ["code, discount_percent, used_count"]),
        ("Notification", ["title, message, kind, is_read"]),
    ]),
    "Facade": ("Facade", [
        ("LearningFacade", ["+quote(course, user, promo)", "+enroll(user, course, promo)", "+course_view(user, course)",
                            "+get_lesson(user, lesson)", "+complete_lesson(user, lesson)", "+submit_quiz(user, lesson, answers)",
                            "+review_attempt(teacher, attempt, points)", "-_finish_course(enrollment)"]),
    ]),
    "Сервіси та репозиторії": (None, [
        ("TeacherService", ["+create_course(spec)", "+add_lesson(module, data)", "+set_status(course, status)", "+stats()"]),
        ("Repository<T>", ["+get(), +list(), +add(), +delete()"]),
        ("CourseRepository", ["+search(q, category, level, ...)"]),
        ("EnrollmentRepository", ["+find(user_id, course_id)"]),
    ]),
    "Singleton": ("Singleton", [
        ("SingletonMeta", ["-_instances, -_lock", "+__call__()"], "metaclass"),
        ("Settings", ["database_url, secret_key", "quiz_pass_threshold"]),
        ("Database", ["engine, session_factory", "+session(), +create_all()"]),
    ]),
    "Factory Method": ("Factory Method", [
        ("UserCreator", ["+create(email, name, password)", "#validate(), #customize()"], None, True),
        ("StudentCreator", []), ("TeacherCreator", []), ("AdminCreator", []),
        ("UserFactory", ["+create(role, **data): User"]),
        ("LessonCreator", ["+create(title, **data): Lesson", "#fill() {abstract}"], None, True),
        ("VideoLessonCreator", []), ("TextLessonCreator", []), ("QuizLessonCreator", []),
        ("LessonFactory", ["+register(kind, creator)", "+create(kind, **data)"]),
    ]),
    "Builder": ("Builder", [
        ("CourseBuilder", ["+with_info(), +in_category()", "+taught_by(), +priced()", "+add_module(), +add_lesson()", "+build(): Course"]),
        ("CourseDirector", ["+construct(spec, teacher_id)"]),
    ]),
    "Composite": ("Composite", [
        ("CourseComponent", ["+duration(), +lesson_ids()", "+progress(completed)", "+to_dict()"], None, True),
        ("LessonLeaf", []),
        ("CompositeComponent", ["children", "+add(child)"]),
        ("ModuleComposite", []), ("CourseComposite", []),
    ]),
    "Strategy": ("Strategy", [
        ("PricingStrategy", ["+calculate(price): PriceQuote"], "interface"),
        ("FreePricing", []), ("RegularPricing", []), ("PromoCodePricing", []), ("LoyaltyPricing", []),
        ("PricingContext", ["+quote(course, user, promo)"]),
        ("GradingStrategy", ["+grade(question, answer)"], "interface"),
        ("SingleChoiceGrader", []), ("MultipleChoiceGrader", []), ("TextAnswerGrader", []),
        ("QuizGrader", ["+grade(questions, answers)"]),
        ("RecommendationStrategy", ["+recommend(user, limit)"], "interface"),
        ("CategoryRecommendation", []), ("PopularityRecommendation", []), ("LevelUpRecommendation", []),
        ("Recommender", ["+recommend(user, limit)"]),
    ]),
    "Observer": ("Observer", [
        ("EventBus", ["+subscribe(event, observer)", "+unsubscribe()", "+publish(event)"]),
        ("Observer", ["+update(event)"], "interface"),
        ("NotificationObserver", []), ("AuditLogObserver", []),
    ]),
    "State": ("State", [
        ("EnrollmentContext", ["+can_learn(), +complete()", "+cancel(), +reactivate()"]),
        ("EnrollmentState", [], None, True),
        ("ActiveState", []), ("CompletedState", []), ("CancelledState", []),
    ]),
    "Template Method": ("Template Method", [
        ("ReportTemplate", ["+generate()  «template method»", "#collect(), #process() {abstract}", "#sort(), #summarize(), #chart()"], None, True),
        ("CoursePopularityReport", []), ("TeacherRatingReport", []), ("FinancialReport", []),
    ]),
    "Proxy": ("Proxy", [
        ("LessonContent", ["+get(lesson_id)"], "interface"),
        ("RealLessonContent", []),
        ("LessonAccessProxy", ["-_check_access(lesson)", "+get(lesson_id)"]),
    ]),
}

CLUSTERS_DOMAIN = list(CLUSTERS.values())[0][1]
INHERIT = [("StudentCreator", "UserCreator"), ("TeacherCreator", "UserCreator"), ("AdminCreator", "UserCreator"),
           ("VideoLessonCreator", "LessonCreator"), ("TextLessonCreator", "LessonCreator"), ("QuizLessonCreator", "LessonCreator"),
           ("LessonLeaf", "CourseComponent"), ("CompositeComponent", "CourseComponent"),
           ("ModuleComposite", "CompositeComponent"), ("CourseComposite", "CompositeComponent"),
           ("ActiveState", "EnrollmentState"), ("CompletedState", "EnrollmentState"), ("CancelledState", "EnrollmentState"),
           ("CoursePopularityReport", "ReportTemplate"), ("TeacherRatingReport", "ReportTemplate"), ("FinancialReport", "ReportTemplate"),
           ("CourseRepository", "RepositoryT"), ("EnrollmentRepository", "RepositoryT")]
REALIZE = [("FreePricing", "PricingStrategy"), ("RegularPricing", "PricingStrategy"), ("PromoCodePricing", "PricingStrategy"),
           ("LoyaltyPricing", "PricingStrategy"), ("SingleChoiceGrader", "GradingStrategy"), ("MultipleChoiceGrader", "GradingStrategy"),
           ("TextAnswerGrader", "GradingStrategy"), ("CategoryRecommendation", "RecommendationStrategy"),
           ("PopularityRecommendation", "RecommendationStrategy"), ("LevelUpRecommendation", "RecommendationStrategy"),
           ("NotificationObserver", "Observer"), ("AuditLogObserver", "Observer"),
           ("RealLessonContent", "LessonContent"), ("LessonAccessProxy", "LessonContent")]
AGGR = [("UserFactory", "UserCreator"), ("LessonFactory", "LessonCreator"), ("CourseDirector", "CourseBuilder"),
        ("CompositeComponent", "CourseComponent"), ("PricingContext", "PricingStrategy"), ("QuizGrader", "GradingStrategy"),
        ("Recommender", "RecommendationStrategy"), ("EventBus", "Observer"), ("EnrollmentContext", "EnrollmentState"),
        ("LessonAccessProxy", "RealLessonContent")]
COMPOSE = [("Course", "Module"), ("Module", "Lesson"), ("Lesson", "Question"), ("Question", "AnswerOption"),
           ("Enrollment", "LessonProgress")]
ASSOC = [("User", "Course"), ("Category", "Course"), ("User", "Enrollment"), ("Course", "Enrollment"),
         ("Enrollment", "Certificate"), ("User", "TestAttempt"), ("Course", "Review"), ("User", "Notification"),
         ("User", "Payment"), ("LearningFacade", "PricingContext"), ("LearningFacade", "QuizGrader"),
         ("LearningFacade", "EventBus"), ("LearningFacade", "LessonAccessProxy"), ("LearningFacade", "EnrollmentContext"),
         ("LearningFacade", "CourseRepository"), ("LearningFacade", "EnrollmentRepository"),
         ("TeacherService", "CourseDirector"), ("TeacherService", "LessonFactory"), ("EnrollmentContext", "Enrollment")]
DEPEND = [("Settings", "SingletonMeta", "metaclass"), ("Database", "SingletonMeta", "metaclass"), ("EventBus", "SingletonMeta", "metaclass"),
          ("CourseBuilder", "LessonFactory", "use"), ("CourseBuilder", "Course", "build"), ("LessonCreator", "Lesson", "create"),
          ("NotificationObserver", "Notification", "create"), ("LearningFacade", "CourseComponent", "use"),
          ("PromoCodePricing", "PromoCode", "use"), ("Recommender", "Course", "")]


DOMAIN = {it[0] for it in CLUSTERS_DOMAIN}


def classes():
    out = ['digraph G {', '  graph [rankdir=TB, fontname="DejaVu Sans", fontsize=16, nodesep=0.25, ranksep=0.55, newrank=true, compound=true, pad=0.3, splines=ortho];',
           '  node [shape=plain, fontname="DejaVu Sans", fontsize=11];', '  edge [fontname="DejaVu Sans", fontsize=9, color="#334155"];']
    for i, (title, (pat, items)) in enumerate(CLUSTERS.items()):
        bg, fg = PAT[pat]
        label = f"«{title}»" if pat else title
        out.append(f'  subgraph cluster_{i} {{ label=<<B>{html.escape(label)}</B>>; style="rounded,filled"; fillcolor="{bg}"; color="#94A3B8";')
        for it in items:
            name, members = it[0], it[1]
            stereo = it[2] if len(it) > 2 else None
            abstract = it[3] if len(it) > 3 else False
            out.append(node(name, members, stereo, fg, abstract))
        out.append("  }")
    k = lambda n: n.replace("<", "").replace(">", "")
    for a, b in INHERIT:
        out.append(f'  "{k(b)}" -> "{k(a)}" [arrowtail=onormal, dir=back];')
    for a, b in REALIZE:
        out.append(f'  "{b}" -> "{a}" [arrowtail=onormal, dir=back, style=dashed];')
    for a, b in AGGR:
        out.append(f'  "{a}" -> "{b}" [arrowtail=odiamond, dir=back];')
    for a, b in COMPOSE:
        out.append(f'  "{a}" -> "{b}" [arrowtail=diamond, dir=back];')
    for a, b in ASSOC:
        cons = "true" if a in DOMAIN and b in DOMAIN else "false"
        out.append(f'  "{a}" -> "{b}" [arrowhead=vee, arrowsize=0.6, constraint={cons}];')
    for a, b, l in DEPEND:
        out.append(f'  "{a}" -> "{b}" [style=dashed, arrowhead=vee, arrowsize=0.6, constraint=false];')
    # Невидимі «розпірки» розкладають кластери по рядах, щоб діаграма вміщалася на аркуш
    titles = list(CLUSTERS)
    rows = [["Singleton", "Factory Method", "Builder"],
            ["Facade", "Сервіси та репозиторії", titles[0]],
            ["Composite", "Strategy"],
            ["Observer", "State", "Template Method", "Proxy"]]
    def names(row):
        return [k(it[0]).replace(" ", "_") for t in row for it in CLUSTERS[t][1]]
    for i, (upper, lower) in enumerate(zip(rows, rows[1:])):
        out.append(f'  spacer{i} [shape=point, style=invis, width=0];')
        for n in names(upper):
            out.append(f'  "{n}" -> spacer{i} [style=invis];')
        for n in names(lower):
            out.append(f'  spacer{i} -> "{n}" [style=invis];')
    out.append("}")
    return "\n".join(out)


def usecase():
    actors = {"Guest": "Гість", "Student": "Студент", "Teacher": "Викладач", "Admin": "Адміністратор"}
    ucs = {
        "UC1": "Переглянути каталог", "UC2": "Фільтрувати курси", "UC3": "Шукати курс", "UC4": "Переглянути\nпрограму курсу",
        "UC5": "Зареєструватися /\nувійти", "UC6": "Перевірити сертифікат", "UC7": "Записатися на курс", "UC8": "Застосувати промокод",
        "UC9": "Оплатити курс", "UC10": "Переглядати відеолекції\nта матеріали", "UC11": "Пройти тест модуля",
        "UC12": "Отримати сертифікат", "UC13": "Відстежувати прогрес,\nісторію навчання", "UC14": "Отримати рекомендації",
        "UC15": "Залишити відгук", "UC16": "Отримувати сповіщення", "UC17": "Створити / редагувати курс",
        "UC18": "Додати модулі,\nуроки, тести", "UC19": "Опублікувати курс", "UC20": "Перевірити тести",
        "UC21": "Статистика успішності\nстудентів", "UC22": "Керувати користувачами", "UC23": "Керувати категоріями",
        "UC24": "Керувати промокодами", "UC25": "Модерувати курси", "UC26": "Формувати звіти",
    }
    links = {"Guest": ["UC1", "UC4", "UC5", "UC6"],
             "Student": ["UC7", "UC10", "UC11", "UC13", "UC14", "UC15", "UC16"],
             "Teacher": ["UC17", "UC19", "UC20", "UC21", "UC16"],
             "Admin": ["UC22", "UC23", "UC24", "UC25", "UC26", "UC17"]}
    rel = [("UC2", "UC1", "extend"), ("UC3", "UC1", "extend"), ("UC8", "UC7", "extend"), ("UC7", "UC9", "include"),
           ("UC12", "UC11", "extend"), ("UC17", "UC18", "include")]
    out = ['digraph U {', '  graph [rankdir=LR, fontname="DejaVu Sans", nodesep=0.18, ranksep=1.1, pad=0.3];',
           '  node [fontname="DejaVu Sans", fontsize=12];', '  edge [fontname="DejaVu Sans", fontsize=10, color="#475569"];']
    for key, title in actors.items():
        out.append(f'  {key} [shape=plain, label=<<TABLE BORDER="0" CELLSPACING="0"><TR><TD><IMG SRC="./actor.png"/></TD></TR><TR><TD><B>{title}</B></TD></TR></TABLE>>];')
    out.append('  subgraph cluster_sys { label=<<B>EduPlatform — система онлайн-освіти</B>>; style="rounded"; color="#4F46E5"; fontsize=15;')
    for key, title in ucs.items():
        out.append(f'    {key} [shape=ellipse, style=filled, fillcolor="#EEF2FF", color="#4F46E5", label="{title}"];')
    out.append("  }")
    out.append('  Student -> Guest [arrowhead=onormal, label="узагальнення"];')
    for a, lst in links.items():
        for u in lst:
            if a in ("Teacher", "Admin"):
                out.append(f"  {u} -> {a} [arrowhead=none];")  # актори праворуч
            else:
                out.append(f"  {a} -> {u} [arrowhead=none];")
    for a, b, t in rel:
        out.append(f'  {a} -> {b} [style=dashed, arrowhead=vee, label="«{t}»", constraint=false];')
    out.append("}")
    return "\n".join(out)


open("./classes.dot", "w").write(classes())
open("./usecase.dot", "w").write(usecase())
