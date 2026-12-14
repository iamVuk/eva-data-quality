"""Pomoćna funkcija za testove: napravi mali sirovi oglas sa ispravnim vrednostima."""
import pandas as pd


def oglas(**izmene):
    red = {
        "id": "T-1", "employer_name": "Test firma", "employer_phone": "060 123 4567",
        "title": "Utovar kamiona", "description": "Utovar robe u kamion, palete.",
        "category": "Utovar i istovar", "municipality": "Zemun",
        "starts_at": "20.12.2026 08:00", "duration_hours": "8", "workers_needed": "2",
        "pay_type": "po satu", "pay_amount_rsd": "700 din", "created_at": "2026-12-01 10:00",
    }
    red.update(izmene)
    return red


def tabela(*redovi):
    return pd.DataFrame(list(redovi))
