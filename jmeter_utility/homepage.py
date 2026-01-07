import ttkbootstrap as ttk

class HomePage(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=40)
        self.parent = parent

        # Configure grid INSIDE the page only
        self.columnconfigure(0, weight=1)
        self.rowconfigure((0, 1, 2, 3), weight=1)

        # Icon
        ttk.Label(self, text="⚙️", font=("Arial", 80)).grid(
            row=0, column=0, pady=(50, 20), sticky="n"
        )

        # Title
        ttk.Label(
            self,
            text="JMeter Automation Utility",
            font=("Arial", 32, "bold"),
            bootstyle="primary"
        ).grid(row=1, column=0, pady=10, sticky="n")

        # Subtitle
        ttk.Label(
            self,
            text="Simplify Your Load Testing Workflow 🚀",
            font=("Arial", 18),
            bootstyle="secondary"
        ).grid(row=2, column=0, pady=(0, 30), sticky="n")

        # Buttons (centered)
        button_frame = ttk.Frame(self)
        button_frame.grid(row=3, column=0, pady=50)

        ttk.Button(
            button_frame,
            text="Script Accelerator",
            bootstyle="success outline",
            command=self.navigate_to_file_upload_page
        ).grid(row=0, column=0, ipadx=40, ipady=16, padx=20)

        ttk.Button(
            button_frame,
            text="Script Validator",
            bootstyle="info outline",
            command=self.navigate_to_validator_file_upload_page
        ).grid(row=0, column=1, ipadx=40, ipady=16, padx=20)

    def navigate_to_file_upload_page(self):
        self.parent.show_page(self.parent.file_upload_page)

    def navigate_to_validator_file_upload_page(self):
        self.parent.show_page(self.parent.validator_file_upload_page)
