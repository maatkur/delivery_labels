import os
import re
from typing import Optional

import win32print
from .layout import Layout
from helpers.date_helper import DateHelper
from components.dialog_window.dialog_window_manager import DialogWindowManager
from database.repositories import RepositoryManager

# Modo dev: sem Zebra, salva o ZPL em output/ em vez de imprimir (DELIVERY_LABELS_DEV=1)
DEV_MODE = os.environ.get("DELIVERY_LABELS_DEV") == "1"
DEV_OUTPUT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "output"))


class Printer:
    @staticmethod
    def find_zebra_printer() -> Optional[str]:
        """Retorna o nome da impressora Zebra redirecionada via RDP, ou None."""
        for printer in win32print.EnumPrinters(2):
            name = printer[2].lower()
            if "redirecionada" in name and "generic / text only" in name:
                return printer[2]
        return None

    @staticmethod
    def get_zebra_printer():
        """Encontra a impressora Zebra redirecionada via RDP."""
        try:
            printer_name = Printer.find_zebra_printer()
            if printer_name is None:
                raise Exception("Impressora Zebra redirecionada não encontrada!")
            return printer_name
        except Exception as e:
            DialogWindowManager.dialog().error(f"Erro ao encontrar impressora: {str(e)}")
            raise

    @staticmethod
    def print_label(label_data: dict) -> None:
        """Gera e imprime etiquetas para o intervalo especificado ou todos os volumes.

        Args:
            label_data (dict): Dados da etiqueta, incluindo 'volumes' e opcionalmente 'interval'.
        """
        zpl_content = ""
        # Mesmo horário em todas as etiquetas do lote e no log
        label_data.setdefault("printed_at", DateHelper.now())
        interval = label_data.get("interval")
        if interval:
            start, end = interval
            if start < 1 or end > label_data["volumes"] or start > end:
                DialogWindowManager.dialog().error("Intervalo inválido para impressão!")
                return
        else:
            start, end = 1, label_data["volumes"]

        for current_label in range(start, end + 1):
            label_data["current_label"] = current_label
            zpl = Layout.generate_label(label_data)
            zpl_content += zpl

        if DEV_MODE and Printer.find_zebra_printer() is None:
            try:
                Printer._save_dev_output(label_data, zpl_content)
                Printer._register_log(label_data, interval)
            except Exception as e:
                DialogWindowManager.dialog().error(f"Erro ao imprimir (modo dev): {str(e)}")
                raise
            return

        printer_name = Printer.get_zebra_printer()
        try:
            hPrinter = win32print.OpenPrinter(printer_name)
            try:
                win32print.StartDocPrinter(hPrinter, 1, ("Etiqueta", None, "RAW"))
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, zpl_content.encode("utf-8"))
                win32print.EndPagePrinter(hPrinter)
                win32print.EndDocPrinter(hPrinter)
                Printer._register_log(label_data, interval)
            finally:
                win32print.ClosePrinter(hPrinter)
        except Exception as e:
            DialogWindowManager.dialog().error(f"Erro ao imprimir: {str(e)}")
            raise

    @staticmethod
    def _register_log(label_data: dict, interval) -> None:
        """Grava a impressão no histórico, adicionando o intervalo ao motivo da reimpressão."""
        log_data = label_data.copy()
        if interval and log_data["is_reprint"]:
            log_data["reprint_reason"] = f"{log_data['reprint_reason']} (intervalo: {interval[0]};{interval[1]})"
        RepositoryManager.printer_logs_repository().create_printer_log(log_data)

    @staticmethod
    def _save_dev_output(label_data: dict, zpl_content: str) -> str:
        """Salva o ZPL gerado em output/ (modo dev, sem Zebra)."""
        os.makedirs(DEV_OUTPUT_DIR, exist_ok=True)
        order = re.sub(r"[^\w-]", "-", str(label_data["order_id"]))
        file_name = f"{order}_{label_data['printed_at'].strftime('%Y%m%d_%H%M%S')}.zpl"
        path = os.path.join(DEV_OUTPUT_DIR, file_name)
        with open(path, "w", encoding="utf-8") as file:
            file.write(zpl_content)
        print(f"[modo dev] Etiqueta salva em {path}")
        return path
