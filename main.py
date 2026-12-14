"""Entry point of Twohundred.

Shows a menu with all tools and starts the tool that the user selects.
"""

from availability_claimer import AvailabilityClaimer
import os

# Logo that is printed on start
banner = """
    ::::::::::: :::       :::  ::::::::  :::    ::: :::    ::: ::::    ::: :::::::::  :::::::::  :::::::::: ::::::::: 
      :+:     :+:       :+: :+:    :+: :+:    :+: :+:    :+: :+:+:   :+: :+:    :+: :+:    :+: :+:        :+:    :+: 
      +:+     +:+       +:+ +:+    +:+ +:+    +:+ +:+    +:+ :+:+:+  +:+ +:+    +:+ +:+    +:+ +:+        +:+    +:+  
    +#+     +#+  +:+  +#+ +#+    +#+ +#++:++#++ +#+    +:+ +#+ +:+ +#+ +#+    +:+ +#++:++#:  +#++:++#   +#+    +:+   
    +#+     +#+ +#+#+ +#+ +#+    +#+ +#+    +#+ +#+    +#+ +#+  +#+#+# +#+    +#+ +#+    +#+ +#+        +#+    +#+    
  #+#      #+#+# #+#+#  #+#    #+# #+#    #+# #+#    #+# #+#   #+#+# #+#    #+# #+#    #+# #+#        #+#    #+#     
  ###       ###   ###    ########  ###    ###  ########  ###    #### #########  ###    ### ########## #########  
"""


class Runtime:
    """Holds the list of tools and starts the selected one."""

    def __init__(self):
        # Menu name -> class of the tool
        self.claimer_register = {"Availability Claimer": AvailabilityClaimer}

    def clear_cmd(self):
        """Clears the console window."""
        os.system("cls" if os.name == "nt" else "clear")

    def launcher(self):
        """Prints the menu, reads the input and starts the selected tool."""
        self.clear_cmd()
        print(banner)

        print("Twohundred v6.1 (proxyless)")
        print("Please select which claimer you want to use: ")

        # Print one numbered line for each tool
        for index, claimer in enumerate(self.claimer_register):
            print(f"[{index + 1}] {claimer}")

        claimer_index = int(input())

        # Start the tool that belongs to the entered number
        for index, claimer_function in enumerate(self.claimer_register.values()):
            if index + 1 == claimer_index:
                name = input("What name would you like to claim: ")
                self.clear_cmd()
                claimer_function(name)

        input("Press enter to exit...")


if __name__ == "__main__":
    runtime = Runtime()
    runtime.launcher()
