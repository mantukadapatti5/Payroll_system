import uuid


class PayoutGatewayInterface:
    def disburse(self, account_number: str, amount: float, beneficiary_name: str) -> dict:
        raise NotImplementedError("Payout gateway implementations must override disburse().")


class MockPayoutGateway(PayoutGatewayInterface):
    def disburse(self, account_number: str, amount: float, beneficiary_name: str) -> dict:
        return {
            "status": "SUCCESS",
            "transaction_reference": f"MOCK-{uuid.uuid4()}",
            "account_number": account_number,
            "amount": str(amount),
            "beneficiary": beneficiary_name,
        }
