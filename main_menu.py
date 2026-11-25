def main_menu():
    print('================================')
    print('Ticket Price Calculator')
    print('================================')
    print('Account Management')
    print('\t1. Login')
    print('\t2. Login as Guest')
    print('\t3. Create New Account')
    print('\t4. Change Password')
    print('\t5. Exit\n')
  
  while user_choice != 5:
    user_choice = int(input('\tSelect an option 1-5: '))
    if user_choice == 1:
      login()
    if user_choice == 2:
      guest()
    if user_choice == 3:
      sign_up()
    if user_choice == 4:
      change_password()
    if user_choice == 5:
      break
    if user_choice < 1 or user_choice > 5:
      print('Invalid entry. Please enter a number from 1-5.')
      
main_menu()
      
  
  
