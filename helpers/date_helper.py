import datetime

import pytz
from PySide6.QtCore import QDate

SAO_PAULO_TZ = pytz.timezone("America/Sao_Paulo")


class DateHelper:

    @staticmethod
    def get_current_date():
        current_date = datetime.datetime.now()
        formatted_date = current_date.strftime("%d/%m/%Y")
        return formatted_date

    @staticmethod
    def now() -> datetime.datetime:
        """Data e hora atuais no fuso de São Paulo, sem microssegundos."""
        return datetime.datetime.now(SAO_PAULO_TZ).replace(microsecond=0)

    @staticmethod
    def to_qdate(date: str):
        return QDate.fromString(date, "dd/MM/yyyy")

    @staticmethod
    def to_sql_date(date: str):
        return datetime.datetime.strptime(date, "%d/%m/%Y").date()
