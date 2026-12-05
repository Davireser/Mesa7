from mesa7.core.seguranca import (
    gerar_hash_senha,
    gerar_token_de_sessao,
    hash_do_token,
    verificar_senha,
)


def test_hash_de_senha_usa_argon2id_e_nao_contem_a_senha() -> None:
    hash_ = gerar_hash_senha("senha-forte-123")

    assert hash_.startswith("$argon2id$")
    assert "senha-forte-123" not in hash_


def test_mesma_senha_gera_hashes_diferentes() -> None:
    # Salt aleatório: dois usuários com a mesma senha não ficam com o mesmo hash.
    assert gerar_hash_senha("igual-igual") != gerar_hash_senha("igual-igual")


def test_verifica_senha_correta_e_incorreta() -> None:
    hash_ = gerar_hash_senha("senha-forte-123")

    assert verificar_senha("senha-forte-123", hash_) is True
    assert verificar_senha("senha-errada", hash_) is False


def test_hash_corrompido_nao_quebra_a_verificacao() -> None:
    assert verificar_senha("qualquer", "isto-nao-e-um-hash") is False


def test_token_de_sessao_e_aleatorio_e_longo() -> None:
    tokens = {gerar_token_de_sessao() for _ in range(100)}

    assert len(tokens) == 100
    assert all(len(t) >= 43 for t in tokens)  # 32 bytes em base64url


def test_hash_do_token_e_deterministico_e_nao_revela_o_token() -> None:
    token = gerar_token_de_sessao()

    assert hash_do_token(token) == hash_do_token(token)
    assert len(hash_do_token(token)) == 64
    assert token not in hash_do_token(token)
