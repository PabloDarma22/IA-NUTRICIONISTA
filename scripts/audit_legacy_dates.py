"""Auditoria somente de leitura de datas do banco anterior à correção.

Nenhuma data é inferida ou substituída. A saída contém apenas IDs de documentos
locais, datas armazenadas e limitações de recuperação.
"""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

DATE_FIELDS = {
    "meal_entries": "timestamp",
    "weight_history": "date",
    "diet_plans": "created_at",
    "reports": "date",
}


def audit(data):
    findings = []
    for table, field in DATE_FIELDS.items():
        records = data.get(table, {})
        counts = Counter(str(record.get(field)) for record in records.values())
        for doc_id, record in records.items():
            value = record.get(field)
            reasons = []
            try:
                if not isinstance(value, str):
                    raise ValueError("Data ausente ou não textual")
                parsed = datetime.fromisoformat(value)
            except ValueError:
                reasons.append("Data ausente ou inválida; instante real não recuperável deste registro.")
            else:
                # Os modelos antigos calculavam o default na importação do módulo.
                reasons.append("Default legado calculado na importação; data real de criação não confirmável apenas pelo banco.")
                if parsed.tzinfo is None:
                    reasons.append("Fuso horário ausente; não é possível inferir o instante UTC.")
                if counts[str(value)] > 1:
                    reasons.append("Data repetida na mesma tabela; possível reutilização do default legado.")
            findings.append(dict(table=table, document_id=doc_id, field=field,
                                 stored_value=value, real_creation_time="unknown", reasons=reasons))
    return findings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    args = parser.parse_args()
    data = json.loads(args.database.read_text())
    print(json.dumps({"source": str(args.database), "findings": audit(data)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
