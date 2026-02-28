# goit-pycore-hw-07

Homework 07 — Assistant Bot (OOP Extended)

## 📌 Features
The assistant bot manages an address book using OOP models:
- `Field`, `Name`, `Phone` (10-digit validation)
- `Birthday` (DD.MM.YYYY validation)
- `Record` (name, phones, optional birthday)
- `AddressBook` (add/find/delete records, upcoming birthdays for next 7 days)

## ✅ Commands
1. `add [name] [phone]` — add a new contact or add phone to existing contact  
2. `change [name] [old_phone] [new_phone]` — change phone  
3. `phone [name]` — show phones  
4. `all` — show all contacts  
5. `add-birthday [name] [DD.MM.YYYY]` — add birthday  
6. `show-birthday [name]` — show birthday  
7. `birthdays` — list birthdays for the next 7 days (weekend → Monday)  
8. `hello` — greeting  
9. `close` or `exit` — exit the program  

## ▶️ Run
```bash
python main.py
Enter a command: add John 1234567890
Contact added.
Enter a command: add-birthday John 01.03.2000
Birthday added.
Enter a command: show-birthday John
John: 01.03.2000
Enter a command: birthdays
Upcoming birthdays:
- John: 03.03.2026
Enter a command: close
Good bye!