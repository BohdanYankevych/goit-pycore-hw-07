from __future__ import annotations

from collections import UserDict
from datetime import datetime, date, timedelta
from typing import List, Optional, Tuple, Callable, Any


# ----------------------------
# Helpers / Decorators
# ----------------------------
def input_error(func: Callable[..., str]) -> Callable[..., str]:
    def wrapper(*args, **kwargs) -> str:
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return f"Error: {e}"
        except KeyError:
            return "Error: Contact not found."
        except IndexError:
            return "Error: Not enough arguments."
        except Exception as e:
            return f"Error: {e}"

    return wrapper


def parse_input(user_input: str) -> Tuple[str, List[str]]:
    user_input = user_input.strip()
    if not user_input:
        return "", []
    parts = user_input.split()
    command = parts[0].lower()
    args = parts[1:]
    return command, args


# ----------------------------
# OOP Models
# ----------------------------
class Field:
    def __init__(self, value: Any):
        self.value = value

    def __str__(self) -> str:
        return str(self.value)


class Name(Field):
    def __init__(self, value: str):
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be empty.")
        super().__init__(value)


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
    """
    Stores birthday as datetime.date.
    Input format: DD.MM.YYYY
    """

    def __init__(self, value: str):
        value = value.strip()
        try:
            dt = datetime.strptime(value, "%d.%m.%Y")
            super().__init__(dt.date())
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")


class Record:
    def __init__(self, name: str):
        self.name = Name(name)
        self.phones: List[Phone] = []
        self.birthday: Optional[Birthday] = None

    def add_phone(self, phone: str) -> None:
        self.phones.append(Phone(phone))

    def remove_phone(self, phone: str) -> None:
        found = self.find_phone(phone)
        if not found:
            raise ValueError("Phone not found.")
        self.phones.remove(found)

    def edit_phone(self, old_phone: str, new_phone: str) -> None:
        found = self.find_phone(old_phone)
        if not found:
            raise ValueError("Old phone not found.")
        new_obj = Phone(new_phone)
        idx = self.phones.index(found)
        self.phones[idx] = new_obj

    def find_phone(self, phone: str) -> Optional[Phone]:
        for p in self.phones:
            if p.value == phone:
                return p
        return None

    def add_birthday(self, birthday_str: str) -> None:
        self.birthday = Birthday(birthday_str)

    def __str__(self) -> str:
        phones_str = "; ".join(p.value for p in self.phones) if self.phones else "no phones"
        bday_str = (
            self.birthday.value.strftime("%d.%m.%Y") if self.birthday else "no birthday"
        )
        return f"Contact name: {self.name.value}, phones: {phones_str}, birthday: {bday_str}"


class AddressBook(UserDict):
    def add_record(self, record: Record) -> None:
        self.data[record.name.value] = record

    def find(self, name: str) -> Optional[Record]:
        return self.data.get(name)

    def delete(self, name: str) -> None:
        if name not in self.data:
            raise KeyError
        del self.data[name]

    def get_upcoming_birthdays(self) -> List[dict]:
        """
        Returns list of dicts:
        [{"name": <name>, "congratulation_date": "DD.MM.YYYY"}, ...]
        For birthdays in the next 7 days (including today).
        If congratulation date falls on Sat/Sun -> moved to Monday.
        Handles 29.02 for non-leap years safely (moves to 28.02).
        """
        today = date.today()
        end_date = today + timedelta(days=7)
        result: List[dict] = []

        for record in self.data.values():
            if not record.birthday:
                continue

            bday: date = record.birthday.value

            # --- SAFETY FOR 29.02 ---
            try:
                bday_this_year = bday.replace(year=today.year)
            except ValueError:
                # If birthday is 29.02 and current year is not leap
                bday_this_year = bday.replace(year=today.year, day=28)

            if bday_this_year < today:
                try:
                    bday_this_year = bday.replace(year=today.year + 1)
                except ValueError:
                    bday_this_year = bday.replace(year=today.year + 1, day=28)

            if today <= bday_this_year <= end_date:
                congratulation_date = bday_this_year

                # weekend -> Monday
                if congratulation_date.weekday() == 5:  # Saturday
                    congratulation_date += timedelta(days=2)
                elif congratulation_date.weekday() == 6:  # Sunday
                    congratulation_date += timedelta(days=1)

                result.append(
                    {
                        "name": record.name.value,
                        "congratulation_date": congratulation_date.strftime("%d.%m.%Y"),
                    }
                )

        # sort by date
        result.sort(
            key=lambda x: datetime.strptime(x["congratulation_date"], "%d.%m.%Y").date()
        )
        return result


# ----------------------------
# Command Handlers
# ----------------------------
@input_error
def add_contact(args: List[str], book: AddressBook) -> str:
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."
    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."
    if phone:
        record.add_phone(phone)
    return message


@input_error
def change_contact(args: List[str], book: AddressBook) -> str:
    name, old_phone, new_phone, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    record.edit_phone(old_phone, new_phone)
    return "Phone updated."


@input_error
def show_phones(args: List[str], book: AddressBook) -> str:
    name, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    if not record.phones:
        return f"{name} has no phones."
    return f"{name}: " + "; ".join(p.value for p in record.phones)


@input_error
def show_all(book: AddressBook) -> str:
    if not book.data:
        return "Address book is empty."
    return "\n".join(str(record) for record in book.data.values())


@input_error
def add_birthday(args: List[str], book: AddressBook) -> str:
    name, bday_str, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    record.add_birthday(bday_str)
    return "Birthday added."


@input_error
def show_birthday(args: List[str], book: AddressBook) -> str:
    name, *_ = args
    record = book.find(name)
    if record is None:
        raise KeyError
    if not record.birthday:
        return f"{name} has no birthday."
    return f"{name}: {record.birthday.value.strftime('%d.%m.%Y')}"


@input_error
def birthdays(book: AddressBook) -> str:
    upcoming = book.get_upcoming_birthdays()
    if not upcoming:
        return "No birthdays in the next 7 days."
    lines = ["Upcoming birthdays:"]
    for item in upcoming:
        lines.append(f"- {item['name']}: {item['congratulation_date']}")
    return "\n".join(lines)


# ----------------------------
# Main loop
# ----------------------------
def main() -> None:
    book = AddressBook()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            break

        if command == "":
            print("Please enter a command.")
            continue

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phones(args, book))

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