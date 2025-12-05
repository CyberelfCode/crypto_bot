"""ANSI color codes for terminal output"""

class Colors:
    """Terminal color codes"""

    # Colors
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    MAGENTA = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'

    # Styles
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

    # Reset
    RESET = '\033[0m'

    @staticmethod
    def green(text):
        """Return text in green"""
        return f"{Colors.GREEN}{text}{Colors.RESET}"

    @staticmethod
    def red(text):
        """Return text in red"""
        return f"{Colors.RED}{text}{Colors.RESET}"

    @staticmethod
    def yellow(text):
        """Return text in yellow"""
        return f"{Colors.YELLOW}{text}{Colors.RESET}"

    @staticmethod
    def blue(text):
        """Return text in blue"""
        return f"{Colors.BLUE}{text}{Colors.RESET}"

    @staticmethod
    def cyan(text):
        """Return text in cyan"""
        return f"{Colors.CYAN}{text}{Colors.RESET}"

    @staticmethod
    def bold(text):
        """Return text in bold"""
        return f"{Colors.BOLD}{text}{Colors.RESET}"

    @staticmethod
    def profit(amount):
        """Color profit green if positive, red if negative"""
        if amount > 0:
            return Colors.green(f"+${amount:.2f}")
        elif amount < 0:
            return Colors.red(f"${amount:.2f}")
        else:
            return f"${amount:.2f}"
