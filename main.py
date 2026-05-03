import argparse
import json
from pathlib import Path

try:
    import tkinter as tk
    from tkinter import scrolledtext
except Exception:
    tk = None
    scrolledtext = None

from retrieval import build_retriever, normalize_text


BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_BASE_PATH = BASE_DIR / "knowledge_base.json"
EXIT_COMMANDS = {"exit", "iesire", "quit"}
HELP_COMMANDS = {"help", "ajutor"}
TOPIC_COMMANDS = {"topics", "subiecte"}
FREE_QUESTION_COMMANDS = {"intrebare", "question"}


def load_knowledge_base() -> dict:
    with KNOWLEDGE_BASE_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def list_topics(knowledge_base: dict) -> str:
    topics = [item.get("title") for item in knowledge_base.get("faqs", []) if item.get("title")]

    if not topics:
        topics = knowledge_base.get("topics", [])

    if not topics:
        return "Nu am subiecte disponibile inca."

    return "Subiecte disponibile: " + ", ".join(topics)


def print_menu(knowledge_base: dict) -> None:
    print("\nMeniu rapid:")

    for index, item in enumerate(knowledge_base.get("faqs", []), start=1):
        print(f"{index}. {item.get('title', f'Subiect {index}')}")

    next_option = len(knowledge_base.get("faqs", [])) + 1
    print(f"{next_option}. Pune o intrebare libera")
    print("0. Iesire")


def get_faq_by_choice(choice: str, knowledge_base: dict) -> dict | None:
    if not choice.isdigit():
        return None

    index = int(choice)
    faqs = knowledge_base.get("faqs", [])

    if 1 <= index <= len(faqs):
        return faqs[index - 1]

    return None


def format_answer(question: str, retriever) -> str:
    result = retriever.find_answer(question)

    if not result.matched_title:
        return result.answer

    method_labels = {
        "semantic": "semantic search",
        "keyword": "keyword matching",
    }
    method_label = method_labels.get(result.method, result.method)

    return (
        f"{result.answer}\n\n"
        f"Subiect identificat: {result.matched_title}\n"
        f"Metoda de cautare: {method_label}"
    )


def build_help_text(knowledge_base: dict, retriever) -> str:
    return (
        "Poti folosi aplicatia in trei moduri:\n"
        "1. Alegi un subiect rapid din lista disponibila.\n"
        "2. Scrii o intrebare direct in aplicatie.\n"
        "3. Tastezi `topics`, `help` sau `exit`.\n\n"
        f"Motor activ: {retriever.status_badge.lower()}.\n"
        f"{list_topics(knowledge_base)}"
    )


def build_welcome_message(knowledge_base: dict, retriever) -> str:
    spotlight = [item.get("title") for item in knowledge_base.get("faqs", [])[:3] if item.get("title")]
    spotlight_text = ", ".join(spotlight) if spotlight else "viza, sponsorship, taxe"

    return (
        f"{knowledge_base.get('welcome_message', 'Te ajut cu intrebari despre munca in UK.')}\n\n"
        "Scrie o intrebare naturala sau foloseste subiectele rapide din stanga.\n"
        f"Incepe cu: {spotlight_text}.\n"
        f"Motor activ: {retriever.status_badge}."
    )


if tk is not None:
    class RoAbroadApp:
        def __init__(self, knowledge_base: dict, retriever) -> None:
            self.knowledge_base = knowledge_base
            self.retriever = retriever
            self.root = tk.Tk()
            self.root.title("RoAbroad Assistant")
            self.root.geometry("1180x760")
            self.root.minsize(960, 680)
            self.colors = {
                "shell": "#E8E4D8",
                "paper": "#FFFBF3",
                "panel": "#F3EBDD",
                "deep": "#183A37",
                "accent": "#C5653B",
                "accent_soft": "#F9E2D2",
                "text": "#24312F",
                "muted": "#66706C",
                "line": "#D8CBB8",
                "assistant_bg": "#F5EEE1",
                "user_bg": "#DDEDE7",
                "button_bg": "#EAF1EC",
                "button_fg": "#183A37",
            }
            self.root.configure(bg=self.colors["shell"])
            self.question_var = tk.StringVar()
            self.chat = None
            self.entry = None

            self._build_ui()
            self._show_welcome_state()

        def run(self) -> None:
            if self.entry is not None:
                self.entry.focus_set()
            self.root.mainloop()

        def _build_ui(self) -> None:
            shell = tk.Frame(self.root, bg=self.colors["shell"], padx=24, pady=24)
            shell.pack(fill="both", expand=True)

            self._build_header(shell)

            content = tk.Frame(shell, bg=self.colors["shell"])
            content.pack(fill="both", expand=True, pady=(18, 0))

            self._build_sidebar(content)
            self._build_main_panel(content)

        def _build_header(self, parent: tk.Frame) -> None:
            intro_lines = self.knowledge_base.get("intro", "RoAbroad Assistant").splitlines()
            hero_title = intro_lines[0] if intro_lines else "RoAbroad Assistant"
            hero_meta = intro_lines[1] if len(intro_lines) > 1 else "Aplicatie locala"

            header = tk.Frame(parent, bg=self.colors["deep"], padx=24, pady=24)
            header.pack(fill="x")

            left = tk.Frame(header, bg=self.colors["deep"])
            left.pack(side="left", fill="x", expand=True)

            tk.Label(
                left,
                text=hero_title,
                bg=self.colors["deep"],
                fg="#FFF9F1",
                font=("Avenir Next", 24, "bold"),
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                left,
                text=self.knowledge_base.get(
                    "welcome_message",
                    "Te ajut cu intrebari despre munca in UK, complet local si fara costuri.",
                ),
                bg=self.colors["deep"],
                fg="#D8E3DF",
                font=("Avenir Next", 11),
                anchor="w",
                justify="left",
                wraplength=640,
            ).pack(fill="x", pady=(8, 0))

            badges = tk.Frame(header, bg=self.colors["deep"])
            badges.pack(side="right")

            self._badge(badges, hero_meta)
            self._badge(badges, self.retriever.status_badge)
            self._badge(badges, "Ruleaza local")
            self._badge(badges, "Fara costuri")

        def _badge(self, parent: tk.Frame, text: str) -> None:
            tk.Label(
                parent,
                text=text,
                bg="#244842",
                fg="#FFF9F1",
                padx=14,
                pady=8,
                font=("Avenir Next", 10, "bold"),
            ).pack(side="top", anchor="e", pady=4)

        def _build_sidebar(self, parent: tk.Frame) -> None:
            sidebar = tk.Frame(
                parent,
                bg=self.colors["panel"],
                width=300,
                padx=18,
                pady=18,
                highlightthickness=1,
                highlightbackground=self.colors["line"],
            )
            sidebar.pack(side="left", fill="y")
            sidebar.pack_propagate(False)

            tk.Label(
                sidebar,
                text="Subiecte rapide",
                bg=self.colors["panel"],
                fg=self.colors["deep"],
                font=("Avenir Next", 16, "bold"),
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                sidebar,
                text="Alege un subiect si vezi raspunsul imediat in conversatie.",
                bg=self.colors["panel"],
                fg=self.colors["muted"],
                font=("Avenir Next", 10),
                justify="left",
                wraplength=240,
                anchor="w",
            ).pack(fill="x", pady=(6, 16))

            for item in self.knowledge_base.get("faqs", []):
                title = item.get("title", "Subiect")
                tk.Button(
                    sidebar,
                    text=title,
                    command=lambda faq=item: self._reply_with_topic(faq),
                    bg=self.colors["button_bg"],
                    fg=self.colors["button_fg"],
                    activebackground="#D7E4DE",
                    activeforeground=self.colors["deep"],
                    relief="flat",
                    bd=0,
                    padx=14,
                    pady=12,
                    anchor="w",
                    justify="left",
                    wraplength=230,
                    font=("Avenir Next", 10, "bold"),
                    cursor="hand2",
                ).pack(fill="x", pady=5)

            info = tk.Frame(
                sidebar,
                bg="#FFF7EC",
                padx=14,
                pady=14,
                highlightthickness=1,
                highlightbackground=self.colors["line"],
            )
            info.pack(fill="x", pady=(18, 0))

            tk.Label(
                info,
                text="Comenzi utile",
                bg="#FFF7EC",
                fg=self.colors["accent"],
                font=("Avenir Next", 12, "bold"),
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                info,
                text="topics  vezi toate subiectele\nhelp    explica utilizarea\nexit    inchide aplicatia",
                bg="#FFF7EC",
                fg=self.colors["text"],
                font=("Avenir Next", 10),
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(8, 0))

        def _build_main_panel(self, parent: tk.Frame) -> None:
            main = tk.Frame(
                parent,
                bg=self.colors["paper"],
                padx=20,
                pady=20,
                highlightthickness=1,
                highlightbackground=self.colors["line"],
            )
            main.pack(side="left", fill="both", expand=True, padx=(18, 0))

            self._build_hero(main)
            self._build_chat(main)
            self._build_composer(main)

        def _build_hero(self, parent: tk.Frame) -> None:
            hero = tk.Frame(parent, bg=self.colors["accent_soft"], padx=18, pady=18)
            hero.pack(fill="x")

            tk.Label(
                hero,
                text="Pune o intrebare simpla si primesti raspuns instant",
                bg=self.colors["accent_soft"],
                fg=self.colors["deep"],
                font=("Avenir Next", 18, "bold"),
                anchor="w",
            ).pack(fill="x")

            tk.Label(
                hero,
                text="Exemple bune: Am nevoie de sponsorship? Cum functioneaza National Insurance? Ce trebuie sa stiu despre salariu?",
                bg=self.colors["accent_soft"],
                fg=self.colors["text"],
                font=("Avenir Next", 10),
                justify="left",
                wraplength=720,
                anchor="w",
            ).pack(fill="x", pady=(6, 14))

            prompt_row = tk.Frame(hero, bg=self.colors["accent_soft"])
            prompt_row.pack(fill="x")

            for item in self.knowledge_base.get("faqs", [])[:3]:
                title = item.get("title", "Subiect")
                tk.Button(
                    prompt_row,
                    text=title,
                    command=lambda faq=item: self._reply_with_topic(faq),
                    bg="#FFF6EC",
                    fg=self.colors["accent"],
                    activebackground="#FCEAD9",
                    activeforeground=self.colors["accent"],
                    relief="flat",
                    bd=0,
                    padx=12,
                    pady=10,
                    font=("Avenir Next", 10, "bold"),
                    cursor="hand2",
                ).pack(side="left", padx=(0, 10))

        def _build_chat(self, parent: tk.Frame) -> None:
            wrapper = tk.Frame(parent, bg=self.colors["paper"])
            wrapper.pack(fill="both", expand=True, pady=(18, 18))

            self.chat = scrolledtext.ScrolledText(
                wrapper,
                wrap="word",
                bg=self.colors["paper"],
                fg=self.colors["text"],
                insertbackground=self.colors["text"],
                relief="flat",
                bd=0,
                padx=10,
                pady=10,
                font=("Avenir Next", 11),
                highlightthickness=1,
                highlightbackground=self.colors["line"],
            )
            self.chat.pack(fill="both", expand=True)
            self.chat.configure(state="disabled")

            self.chat.tag_configure(
                "assistant_name",
                foreground=self.colors["accent"],
                font=("Avenir Next", 10, "bold"),
                spacing1=6,
            )
            self.chat.tag_configure(
                "assistant_body",
                foreground=self.colors["text"],
                background=self.colors["assistant_bg"],
                font=("Avenir Next", 11),
                lmargin1=12,
                lmargin2=12,
                rmargin=140,
                spacing3=14,
            )
            self.chat.tag_configure(
                "user_name",
                foreground=self.colors["deep"],
                font=("Avenir Next", 10, "bold"),
                justify="right",
                spacing1=6,
            )
            self.chat.tag_configure(
                "user_body",
                foreground=self.colors["deep"],
                background=self.colors["user_bg"],
                font=("Avenir Next", 11),
                lmargin1=180,
                lmargin2=180,
                rmargin=12,
                justify="right",
                spacing3=14,
            )

        def _build_composer(self, parent: tk.Frame) -> None:
            composer = tk.Frame(parent, bg=self.colors["paper"])
            composer.pack(fill="x")

            entry_shell = tk.Frame(
                composer,
                bg="#FFFFFF",
                padx=12,
                pady=12,
                highlightthickness=1,
                highlightbackground=self.colors["line"],
            )
            entry_shell.pack(side="left", fill="x", expand=True)

            self.entry = tk.Entry(
                entry_shell,
                textvariable=self.question_var,
                relief="flat",
                bd=0,
                bg="#FFFFFF",
                fg=self.colors["text"],
                insertbackground=self.colors["text"],
                font=("Avenir Next", 12),
            )
            self.entry.pack(fill="x")
            self.entry.bind("<Return>", self._submit_question)

            action_bar = tk.Frame(composer, bg=self.colors["paper"])
            action_bar.pack(side="left", padx=(12, 0))

            tk.Button(
                action_bar,
                text="Trimite",
                command=self._submit_question,
                bg=self.colors["deep"],
                fg="#FFF9F1",
                activebackground="#24524B",
                activeforeground="#FFF9F1",
                relief="flat",
                bd=0,
                padx=20,
                pady=12,
                font=("Avenir Next", 11, "bold"),
                cursor="hand2",
            ).pack(side="left")

            tk.Button(
                action_bar,
                text="Curata",
                command=self._reset_chat,
                bg="#F2E8DA",
                fg=self.colors["text"],
                activebackground="#E7D9C3",
                activeforeground=self.colors["text"],
                relief="flat",
                bd=0,
                padx=18,
                pady=12,
                font=("Avenir Next", 11, "bold"),
                cursor="hand2",
            ).pack(side="left", padx=(10, 0))

        def _show_welcome_state(self) -> None:
            self._append_message(
                "Asistent",
                build_welcome_message(self.knowledge_base, self.retriever),
                is_user=False,
            )

        def _reset_chat(self) -> None:
            if self.chat is None:
                return

            self.chat.configure(state="normal")
            self.chat.delete("1.0", "end")
            self.chat.configure(state="disabled")
            self._show_welcome_state()

        def _append_message(self, author: str, text: str, *, is_user: bool) -> None:
            if self.chat is None:
                return

            name_tag = "user_name" if is_user else "assistant_name"
            body_tag = "user_body" if is_user else "assistant_body"

            self.chat.configure(state="normal")
            self.chat.insert("end", f"{author}\n", name_tag)
            self.chat.insert("end", f"{text}\n\n", body_tag)
            self.chat.configure(state="disabled")
            self.chat.see("end")

        def _reply_with_topic(self, faq: dict) -> None:
            title = faq.get("title", "Subiect")
            answer = faq.get("answer", "Nu am gasit raspunsul pentru acest subiect.")
            self._append_message("Tu", title, is_user=True)
            self._append_message("Asistent", answer, is_user=False)

        def _submit_question(self, event=None) -> str | None:
            question = self.question_var.get().strip()

            if not question:
                return "break"

            self.question_var.set("")
            self._handle_input(question)
            return "break"

        def _handle_input(self, user_input: str) -> None:
            normalized_input = normalize_text(user_input)
            self._append_message("Tu", user_input, is_user=True)

            if normalized_input in EXIT_COMMANDS or normalized_input == "0":
                self._append_message("Asistent", "Inchid aplicatia. Mult succes!", is_user=False)
                self.root.after(500, self.root.destroy)
                return

            if normalized_input in HELP_COMMANDS:
                self._append_message(
                    "Asistent",
                    build_help_text(self.knowledge_base, self.retriever),
                    is_user=False,
                )
                return

            if normalized_input in TOPIC_COMMANDS:
                self._append_message("Asistent", list_topics(self.knowledge_base), is_user=False)
                return

            if normalized_input in FREE_QUESTION_COMMANDS:
                self._append_message(
                    "Asistent",
                    "Scrie direct intrebarea in campul de jos, iar eu caut raspunsul pentru tine.",
                    is_user=False,
                )
                return

            selected_faq = get_faq_by_choice(normalized_input, self.knowledge_base)
            if selected_faq:
                self._append_message("Asistent", selected_faq["answer"], is_user=False)
                return

            self._append_message("Asistent", format_answer(user_input, self.retriever), is_user=False)


def run_cli(knowledge_base: dict, retriever) -> None:
    free_question_option = str(len(knowledge_base.get("faqs", [])) + 1)

    print(knowledge_base.get("intro", "RoAbroad Assistant"))
    print("\nBun venit la RoAbroad Assistant!")
    print(knowledge_base.get("welcome_message", "Te ajut cu intrebari despre munca in UK."))
    print(f"Motor activ: {retriever.status_badge}")
    print("Alege un numar din meniu sau scrie direct o intrebare.")
    print("Scrie `help` pentru ajutor sau `exit` ca sa inchizi programul.")

    while True:
        print_menu(knowledge_base)
        user_input = input("\nAlegerea ta: ").strip()
        normalized_input = normalize_text(user_input)

        if not user_input:
            print("Scrie o intrebare ca sa te pot ajuta.")
            continue

        if normalized_input in EXIT_COMMANDS or normalized_input == "0":
            print("\nMult succes!")
            break

        if normalized_input in HELP_COMMANDS:
            print(build_help_text(knowledge_base, retriever))
            continue

        if normalized_input in TOPIC_COMMANDS:
            print(list_topics(knowledge_base))
            continue

        selected_faq = get_faq_by_choice(normalized_input, knowledge_base)
        if selected_faq:
            print("\nRaspuns:")
            print(selected_faq["answer"])
            continue

        if normalized_input in FREE_QUESTION_COMMANDS or normalized_input == free_question_option:
            question = input("\nScrie intrebarea ta: ").strip()

            if not question:
                print("Nu am primit nicio intrebare.")
                continue

            if normalize_text(question) in EXIT_COMMANDS:
                print("\nMult succes!")
                break

            print("\nCaut raspunsul pentru tine...")
            print(format_answer(question, retriever))
            continue

        print("\nCaut raspunsul pentru tine...")
        print(format_answer(user_input, retriever))


def run_gui(knowledge_base: dict, retriever) -> None:
    if tk is None or scrolledtext is None:
        print("Interfata grafica nu este disponibila in acest mediu. Pornesc varianta din terminal.\n")
        run_cli(knowledge_base, retriever)
        return

    try:
        app = RoAbroadApp(knowledge_base, retriever)
        app.run()
    except tk.TclError:
        print("Nu am putut porni interfata grafica. Pornesc varianta din terminal.\n")
        run_cli(knowledge_base, retriever)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="RoAbroad Assistant")
    parser.add_argument(
        "--cli",
        action="store_true",
        help="porneste varianta clasica din terminal",
    )
    parser.add_argument(
        "--retrieval-mode",
        choices=("auto", "semantic", "keyword"),
        default="auto",
        help="alege strategia de cautare folosita pentru raspunsuri",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    knowledge_base = load_knowledge_base()
    retriever = build_retriever(knowledge_base, mode=args.retrieval_mode)

    if args.cli:
        run_cli(knowledge_base, retriever)
        return

    run_gui(knowledge_base, retriever)


if __name__ == "__main__":
    main()
