from src.pipeline import run_pipeline


result = run_pipeline(
    cnpj="13660104",
    customer_type="F",
    limit=None,
)

print("Run ID:", result["run_id"])
print("Extraídos:", result["extracted"])
print("Válidos:", result["valid"])
print("Rejeitados:", result["rejected"])
print("Inseridos:", result["inserted"])
print("Atualizados:", result["updated"])
print("Inalterados:", result["unchanged"])
print("Removidos:", result["removed"])
print("Eventos persistidos:", result["event_count"])

print("Eventos:")

for event in result["events"]:
    print(event)