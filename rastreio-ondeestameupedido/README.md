# Rastreio – Onde está meu pedido

Script em Python (só biblioteca padrão, Python 3.10+) que consulta pedidos do
[ondeestameupedido.com.br](https://ondeestameupedido.com.br) direto na API usada pelo site
(`https://freterapido.com/api/external/quotes/<código>/tracking`).

```bash
python3 rastreio.py FR261130T75ZV            # status + histórico
python3 rastreio.py FR261130T75ZV --json     # resposta bruta da API
python3 rastreio.py FR261130T75ZV --watch 15 # consulta a cada 15 min e avisa quando mudar
```

No modo `--watch`, o script para sozinho quando o pedido é entregue.
