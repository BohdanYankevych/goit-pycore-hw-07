from __future__ import annotations

from collections import UserDict
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple


# -------------------- Decorator --------------------
def input_error(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Value error: {e}"
        except KeyError as e:
            return f"Key error: {e}"
        except IndexError:
            return "Not enough arguments. Check command format."
        except Exception as e:
            return f"Unexpected error: {e}"
    return wrapper


# -------------------- Models --------------------
class Field:
    def __init__(self, value):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    pass


class Phone(Field):
    def __init__(self, value: str):
        value = value.strip()
        if not self._is_valid(value):
            raise ValueError("Phone number must contain exactly 10 digits.")
        super().__init__(value)

    @staticmethod
    def _is_valid(value: str) -> bool:
        return value.isdigit() and len(value) == 10


class Birthday(Field):
    def __init__(self, value: str):
        value = value.strip()
        try:
            # формат DD.MM.YYYY
            dt = datetime.strptime(value, "%d.%m.%Y").date()
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")
        super().__init__(dt)

    def __str__(self) -> str:
        # показуємо красиво назад як DD.MM.YYYY
        return self.value.strftime("%d.%m.%Y")


class Record:
    def __init__(self, name: str):
        self.name = Name(name.strip())
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        phone_obj = Phone(phone)
        # щоб не було дублікатів:
        if any(p.value == phone_obj.value for p in self.phones):
            raise ValueError("This phone already exists for the contact.")
        self.phones.append(phone_obj)

    def remove_phone(self, phone: str) -> None:
        phone = phone.strip()
        phone_obj = self.find_phone(phone)
        if phone_obj is None:
            raise ValueError("Phone not found.")
        self.phones.remove(phone_obj)

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        old_phone = old_phone.strip()
        phone_obj = self.find_phone(old_phone)
        if phone_obj is None:
            raise ValueError("Old phone not found.")
        new_phone_obj = Phone(new_phone)  # валідація
        # перевірка на дубль
        if any(p.value == new_phone_obj.value for p in self.phones):
            raise ValueError("New phone already exists for the contact.")
        phone_obj.value = new_phone_obj.value

    def find_phone(self, phone: str) -> Optional[Phone]:
        phone = phone.strip()
        for p in self.phones:
            if p.value == phone:
                return p
        return None

    def add_birthday(self, birthday: str) -> None:
        # тільки 1 birthday
        self.birthday = Birthday(birthday)

    def __str__(self) -> str:
        phones_str = "; ".join(p.value for p in self.phones) if self.phones else "no phones"
        bday_str = str(self.birthday) if self.birthday else "no birthday"
        return f"Contact name: {self.name.value}, phones: {phones_str}, birthday: {bday_str}"


class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        return self.data.get(name.strip())

    def delete(self, name: str) -> None:
        name = name.strip()
        if name not in self.data:
            raise ValueError("Contact not found.")
        del self.data[name]

    def get_upcoming_birthdays(self) -> List[dict]:
        """
        Повертає список словників:
        [{"name": "John", "congratulation_date": "2026-03-02"}, ...]
        Логіка:
        - беремо наступні 7 днів включно з сьогодні
        - якщо день народження припадає на вихідні (сб/нд), переносимо привітання на понеділок
        """
        today = date.today()
        end_date = today + timedelta(days=7)

        result = []

        for record in self.data.values():
            if not record.birthday:
                continue

            bday: date = record.birthday.value
            # день народження в поточному році
            bday_this_year = bday.replace(year=today.year)

            # якщо вже було цього року — беремо наступний рік
            if bday_this_year < today:
                bday_this_year = bday_this_year.replace(year=today.year + 1)

            if today <= bday_this_year <= end_date:
                congrats_date = bday_this_year
                # 5 = Saturday, 6 = Sunday
                if congrats_date.weekday() == 5:
                    congrats_date = congrats_date + timedelta(days=2)
                elif congrats_date.weekday() == 6:
                    congrats_date = congrats_date + timedelta(days=1)

                result.append(
                    {
                        "name": record.name.value,
                        "congratulation_date": congrats_date.strftime("%d.%m.%Y"),
                    }
                )

        # щоб було зручно читати: сортуємо по даті
        result.sort(key=lambda x: datetime.strptime(x["congratulation_date"], "%d.%m.%Y").date())
        return result


# -------------------- CLI helpers --------------------
def parse_input(user_input: str) -> Tuple[str, List[str]]:
    user_input = user_input.strip()
    if not user_input:
        return "", []
    parts = user_input.split()
    command = parts[0].lower()
    args = parts[1:]
    return command, args


# -------------------- Handlers --------------------
@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    record.add_phone(phone)
    return message


@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record is None:
        return "Contact not found."
    record.edit_phone(old_phone, new_phone)
    return "Phone changed."


@input_error
def show_phone(args: List[str], book: AddressBook) -> str:
    name, *_ = args
    record = book.find(name)
    if record is None:
        return "Contact not found."
    if not record.phones:
        return f"{name}: no phones"
    return f"{name}: " + "; ".join(p.value for p in record.phones)


@input_error
def show_all(book: AddressBook) -> str:
    if not book.data:
        return "Address book is empty."
    lines = [str(record) for record in book.data.values()]
    return "\n".join(lines)


@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    name, birthday_str, *_ = args
    record = book.find(name)
    if record is None:
        return "Contact not found."
    record.add_birthday(birthday_str)
    return "Birthday added."


@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    name, *_ = args
    record = book.find(name)
    if record is None:
        return "Contact not found."
    if not record.birthday:
        return "Birthday is not set for this contact."
    return f"{record.name.value}: {record.birthday}"


@input_error
def birthdays(book: AddressBook) -> str:
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No birthdays in the next 7 days."
    lines = ["Upcoming birthdays:"]
    for item in upcoming:
        lines.append(f"- {item['name']}: {item['congratulation_date']}")
    return "\n".join(lines)


# -------------------- Main loop --------------------
def main():
    book = AddressBook()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()