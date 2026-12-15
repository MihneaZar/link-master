from ConsoleListInterface import MenuInterface, waitForEnter, cls
from link_master import DATAPATH, KEEP_EMAIL, gkeep_upload
from termcolor import colored
from readchar import key
import yaml
import sys
import os

try:
    gpsoauth_import = True
    import gpsoauth
except ModuleNotFoundError:
    gpsoauth_import = False

sys.stderr = open(f'{DATAPATH}\\errors.txt', "a")


FULL_EXPLANATION = colored("""This is the setup for the optional feature of being able to save your links to Google Keep.
For this, the program needs your account's Master Token - which provides full access to your Google account, through the APIs.
Because of that, you need to be careful in handling it - just like you'd handle a password.

If you already have a Master Token, you can provide it to this setup app directly, in the second option.
If you don't, you can use an Access Token - the explanation is provided when you select the third option.

Additionally, if you use multiple programs that access your Google Keep through the gkeepapi library, you can set up a special file to be the cache for it, and you can provide its path here through the fourth option.

Important Note: this program saves your sensitive Master Token only on your computer, in the 'metadata/.paths' file.
""", "light_blue")

ACCESS_INSTRUCTIONS = f"""{colored("Follow the instructions at https://github.com/rukins/gpsoauth-java/blob/b74ebca999d0f5bd38a2eafe3c0d50be552f6385/README.md#receiving-an-authentication-token.", "light_blue")}\n\
Then paste the Access Token here (or leave empty to cancel):
"""


def test_gkeep_upload():
    try:
        gkeep_upload()
        print(colored("Google Keep upload is working.", "light_blue"))
        print("Press enter to continue.")
        waitForEnter()
    except Exception as e:
        print(f"\n{colored('Error', 'light_blue')}: {type(e).__name__}{colored('.', 'light_blue')}")
        if type(e).__name__ == 'ModuleNotFoundError':
            error_message = "The 'gkeepapi' library is missing.\nPlease install it with 'pip3 install gkeepapi' to be able to upload the link lists to Google Keep."
        elif type(e).__name__ == 'LoginException':
            error_message = "Master Token authentification failed, check that it is correct or retry obtaining it with an Access Token."
        elif type(e).__name__ == 'FileNotFoundError' or type(e).__name__ == 'OSError' or type(e).__name__ == 'JSONDecodeError':
            error_message = "The cache file path is broken, or it is not JSON-formatted.\nThis path will be removed, but you can change it back to an existing JSON file through the fourth setup option."
            KEEP_TOKEN = open(f'{DATAPATH}/.paths', 'r', encoding='utf-8').readline()
            open(f'{DATAPATH}/.paths', 'w', encoding='utf-8').write(KEEP_TOKEN)
        else:
            error_message = "Unknown error type."

        print(colored(error_message, "light_blue"))
        print()
        input("Press enter to continue.")
        waitForEnter()

# get absolute path of file/directory, whilst also checking for things and raising an error if check fails
def get_path(path, must_exist=True, check_dir=False, check_file=False, replace_quotes=True):
    if path == "":
        raise ValueError("empty")
    
    if path.isspace():
        raise ValueError("space")
    
    realpath = os.path.realpath(path)
    
    if must_exist and not os.path.exists(realpath):
        raise ValueError("not exists")
    
    if check_dir and not os.path.isdir(realpath):
        raise ValueError("not dir")
    
    if check_file and not os.path.isfile(realpath):
        raise ValueError("not file")

    if replace_quotes:
        realpath = realpath.replace('\"', '')
        realpath = realpath.replace('\'', '')
    
    return realpath

def keep_menu():
    menu = MenuInterface(yaml.safe_load(open(f"{DATAPATH}/keep_menu.yaml")), edgeColor="blue", dontPrintMenu=True)

    while True:
        info_message = ""
        if os.path.exists(f"{DATAPATH}/.paths"):
            with open(f"{DATAPATH}/.paths", 'r', encoding='utf-8') as file:
                lines = file.readlines()
                KEEP_TOKEN = lines[0].replace('\n', '') if lines else ""
                KEEP_PATH  = lines[1].replace('\n', '') if 2 <= len(lines) else ""

                if KEEP_TOKEN: 
                    info_message += colored("There is a saved Master Token.", "light_blue") + '\n'
                
                if KEEP_PATH:
                    info_message += colored("There is a saved path for Keep Cache.", "light_blue") + '\n'

        menu.changeMainMenuTitle(colored("Manage your Keep Token and Cache file\n", "blue") + info_message)   
                
        path = menu.interactWithMenu()

        option = path[0]
        option = option[:option.find(' ')] if ' ' in option else option

        if option == "What":
            menu.separateInteraction(message=FULL_EXPLANATION, startAtTop=True, printEdges=False)
            continue

        if option == "Change":
            KEEP_TOKEN = menu.separateInteraction(function=lambda: input(colored("Paste Master Token here or leave empty to cancel:\n", "light_blue")), showCursor=True, printEdges=False)
            if KEEP_TOKEN and not KEEP_TOKEN.isspace():
                if os.path.exists(f"{DATAPATH}/.paths"):
                    with open(f"{DATAPATH}/.paths", 'r', encoding='utf-8') as file:
                        lines = file.readlines()
                        KEEP_PATH = lines[1].replace('\n', '') if 2 <= len(lines) else ""

                else:
                    KEEP_PATH = ""
                
                with open(f"{DATAPATH}/.paths", 'w', encoding='utf-8') as file:
                    file.write(f"{KEEP_TOKEN}\n{KEEP_PATH}")
                
                menu.separateInteraction(message=colored("Master Token saved.\n", "light_blue"))

        if option == "Use":
            if not gpsoauth_import:
                menu.separateInteraction(message=colored("In order to obtain a Master Token from the Access Token, the gpsoauth library is needed.\n", "light_blue"))
                continue

            while True:
                try:
                    ACCESS_TOKEN = menu.separateInteraction(function=lambda: input(ACCESS_INSTRUCTIONS), showCursor=True, printEdges=False)
                    
                    if not ACCESS_TOKEN or ACCESS_TOKEN.isspace():
                        break

                    # clearing screen since token procurement takes a moment
                    cls()
                    master_response = gpsoauth.exchange_token(KEEP_EMAIL, ACCESS_TOKEN, '0123456789abcdef')
                    KEEP_TOKEN = master_response['Token']
                    
                    if os.path.exists(f"{DATAPATH}/.paths"):
                        with open(f"{DATAPATH}/.paths", 'r', encoding='utf-8') as file:
                            lines = file.readlines()
                            KEEP_PATH = lines[1].replace('\n', '') if 2 <= len(lines) else ""

                    else:
                        KEEP_PATH = ""
                        
                    with open(f"{DATAPATH}/.paths", 'w', encoding='utf-8') as file:
                        file.write(f"{KEEP_TOKEN}\n{KEEP_PATH}")
                    
                    menu.separateInteraction(message=colored("Master Token saved.\n", "light_blue"))
                    break
                    
                except KeyError:
                    menu.separateInteraction(message=colored("Authentification failed, Master Token was not received.\n", "light_blue"))

        if option == "Set":
            while True:
                if os.path.exists(f"{DATAPATH}/.paths"):
                    with open(f"{DATAPATH}/.paths", 'r', encoding='utf-8') as file:
                        lines = file.readlines()
                        KEEP_PATH = lines[1].replace('\n', '') if 2 <= len(lines) else ""

                else:
                    KEEP_PATH = ""

                if KEEP_PATH:
                    input_prompt = colored("Current saved path: ", "blue") + colored(KEEP_PATH, "light_blue")
                else:
                    input_prompt = colored("No path saved, using default: ", "blue") + colored(f'{DATAPATH}\\.keep.json', "light_blue")
                
                input_prompt += '\n' + colored("Paste path to new Keep Cache file, or leave empty to cancel", "light_blue") + '\n'
                KEEP_PATH = menu.separateInteraction(function=lambda: input(input_prompt), showCursor=True, printEdges=False)
                try:
                    KEEP_PATH = get_path(KEEP_PATH, must_exist=False)
                    
                    if os.path.exists(f"{DATAPATH}/.paths"):
                        with open(f"{DATAPATH}/.paths", 'r', encoding='utf-8') as file:
                            KEEP_TOKEN = file.readline().replace('\n', '')

                    else:
                        KEEP_TOKEN = ""
                    
                    with open(f"{DATAPATH}/.paths", 'w', encoding='utf-8') as file:
                        file.write(f"{KEEP_TOKEN}\n{KEEP_PATH}")

                    menu.separateInteraction(message=colored("Cache filepath saved.\n", "light_blue"))

                    break

                except Exception as e:
                    error = str(e)

                    if error in ["empty", "space"]:
                        break
                    elif error == "not file":
                        error_message = "Path leads to a directory or another non-file system object.\n" 
                    elif error == "not exists":
                        error_message = "Path does not lead to an existing file.\n"
                    else:
                        error_message = "Unknown error.\n"

                    menu.separateInteraction(message=colored(error_message, "light_blue"))


        if option == "Test":
            menu.separateInteraction(function=test_gkeep_upload, printEdges=False)
            continue

        if option in ["Exit", key.ESC, key.BACKSPACE]:
            menu.exitInterface()
            return
        

if __name__ == "__main__":
    keep_menu()