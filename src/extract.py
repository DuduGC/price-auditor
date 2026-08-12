import requests
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from src.logger import get_logger

logger = get_logger("extract")


BASE_URL = (
    "https://olinda.bcb.gov.br/olinda/servico/"
    "Informes_ListaTarifasPorInstituicaoFinanceira/"
    "versao/v1/odata/"
    "ListaTarifasPorInstituicaoFinanceira"
    "(PessoaFisicaOuJuridica=@PessoaFisicaOuJuridica,CNPJ=@CNPJ)"
)


def fetch_tariffs(
    cnpj,
    customer_type,
    limit=5,
):
    if customer_type not in ("F", "J"):
        raise ValueError(
            "customer_type deve ser 'F' ou 'J'."
        )

    params = {
        "@PessoaFisicaOuJuridica": f"'{customer_type}'",
        "@CNPJ": f"'{cnpj}'",
        "$format": "json",
    }

    if limit is not None:
        params["$top"] = limit

    session = create_http_session()

    logger.info(
        (
            "Consultando tarifas | "
            "cnpj=%s | customer_type=%s"
        ),
        cnpj,
        customer_type,
    )

    try:
        response = session.get(
            BASE_URL,
            params=params,
            timeout=10,
        )
    except requests.Timeout:
        logger.exception(
            "Timeout ao consultar API."
        )
        raise
    except requests.ConnectionError:
        logger.exception(
            "Erro de conexão ao consultar API."
        )
        raise

    logger.info(
        "Resposta recebida | status=%s",
        response.status_code,
    )

    try:
        response.raise_for_status()
    except requests.HTTPError:
        logger.exception(
            "Erro HTTP ao consultar API | status=%s",
            response.status_code,
        )
        raise

    data = response.json()

    if "value" not in data:
        raise ValueError(
            "Resposta da API não contém o campo 'value'."
        )

    return data["value"]


def create_http_session():
    retry_strategy = Retry(
        total=3,
        backoff_factor=0.5,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504,
        ],
        allowed_methods=["GET"],
    )

    adapter = HTTPAdapter(
        max_retries=retry_strategy,
    )

    session = requests.Session()

    session.mount(
        "https://",
        adapter,
    )

    return session