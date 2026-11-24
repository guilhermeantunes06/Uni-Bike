"""Adaptadores e simuladores de sistemas externos (IoT MQTT / SSO Institucional)."""


class IoTLockSimulator:
    """Simulador do módulo IoT da e-bike para desbloqueio/bloqueio remoto."""

    def __init__(self, fail_ebike_ids: set[str] | None = None) -> None:
        self.fail_ebike_ids = fail_ebike_ids or set()

    def send_unlock_command(self, ebike_id: str) -> bool:
        """Simula o envio do comando de desbloqueio por MQTT/TLS e confirmação da tranca."""
        if not ebike_id or ebike_id in self.fail_ebike_ids:
            return False
        return True

    def send_lock_command(self, ebike_id: str) -> bool:
        """Simula a confirmação do fecho mecânico da tranca IoT via canal cifrado (RNF-06)."""
        if not ebike_id or ebike_id in self.fail_ebike_ids:
            return False
        return True


class SSOSimulator:
    """Simulador do fornecedor de identidade institucional (OAuth2 / OIDC)."""

    SUPPORTED_PROVIDERS = {"google_workspace", "entra_id"}

    def authenticate_federated(
        self,
        email: str,
        provider: str = "google_workspace",
        password: str | None = None,
    ) -> dict[str, str]:
        """Simula a validação federada do utilizador pelo email institucional e IdP."""
        normalized_provider = provider.strip().lower()
        if normalized_provider not in self.SUPPORTED_PROVIDERS:
            raise ValueError(f"Fornecedor SSO não suportado: {provider}")

        if password is not None and not password.strip():
            raise ValueError("A palavra-passe é obrigatória.")

        cleaned_email = email.strip().lower()
        if "@" not in cleaned_email or cleaned_email.startswith("@") or cleaned_email.endswith("@"):
            raise ValueError("Formato de email institucional inválido.")

        local_part, domain = cleaned_email.rsplit("@", 1)
        if "." not in domain:
            raise ValueError("Domínio de email institucional inválido.")

        display_name = local_part.replace(".", " ").title()
        return {
            "email": cleaned_email,
            "domain": domain,
            "provider": normalized_provider,
            "name": display_name,
        }
