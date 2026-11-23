credential_dict = {}

def login():
  print('================================')
  print('Login')
  print('================================')
  print(f'Enter your credentials (type q to return to main page):\n')

  login_attempts = 0
  while login_attempts < 3:
    username = input('Enter username: ')
    if username == 'q':
      return
    password = input('Enter password: ')
    for check in credential_dict:
      if username in credential_dict and password == credential_dict[username]:
        password = input('Password: ')
        for username in credential_dict and password in credential_dict[username]:
          print('Login successful')
          user_menu(username)
          return
          
      if username != credential_dict:
        print('Username does not exist. Try again.')
        login_attempts +=1
        print(f'Attempts left: {3 - login_attempts}')
        if login_attempts == 3:
          print('Too many failed attempts. \n Returning to main menu...')
          main_menu()

login()
