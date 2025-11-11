from views.main_window import MainApp
from controllers.controller import GUIController

def main():
    app = MainApp()
    controller = GUIController(app)
    app.run()

if __name__ == "__main__":
    main()
