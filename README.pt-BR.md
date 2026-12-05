<div align="center">

<img src="docs/assets/emblem.svg" alt="Emblema do Higgsfield Director PRO" width="420">

# HIGGSFIELD DIRECTOR PRO

### Grandes produções planejam primeiro, testam pequeno e só então gastam

**Uma skill aberta que leva isso ao vídeo com IA no Higgsfield: as ferramentas gratuitas fazem o que podem, e cada crédito tem preço à vista e espera o seu ok.**

![Versão](https://img.shields.io/github/v/release/rniedson/hfd?label=vers%C3%A3o)
![Funciona com](https://img.shields.io/badge/funciona%20com-Claude%20Code%20%7C%20Codex-D97757)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB)
![Dependências](https://img.shields.io/badge/depend%C3%AAncias-nenhuma-2ea44f)
[![Testes](https://github.com/rniedson/hfd/actions/workflows/tests.yml/badge.svg)](https://github.com/rniedson/hfd/actions/workflows/tests.yml)
![Último commit](https://img.shields.io/github/last-commit/rniedson/hfd?label=%C3%BAltimo%20commit)
![Tamanho](https://img.shields.io/github/repo-size/rniedson/hfd?label=tamanho)
![Licença](https://img.shields.io/badge/c%C3%B3digo-MIT-blue)
![Não oficial](https://img.shields.io/badge/n%C3%A3o%20oficial-sem%20v%C3%ADnculo%20com%20o%20Higgsfield-b45309)

[Como funciona](#como-funciona) · [Por que usar](#por-que-usar) · [Começo rápido](#começo-rápido) · [O que tem aqui](#o-que-tem-aqui) · [Site](https://rniedson.github.io/hfd/)

[English](README.md) · **Português**

</div>

> [!IMPORTANT]
> **Projeto não oficial**, não é feito, aprovado nem mantido pelo Higgsfield. Para conta, créditos ou o conector, fale
> com o Higgsfield. Veja o [Aviso](#aviso).

## Como funciona

Os modelos do Higgsfield já se saem bem com um pedido simples. Esta skill mantém o seu pedido como você disse e põe o
esforço no processo em volta dele: um passo de cada vez, uma prévia barata antes de cada passo caro e cada crédito à
vista.

| Passo | O que você vê | Quanto custa | O que você decide |
|---|---|---|---|
| 1. O plano | a ideia, as tomadas, o modelo e os prompts, em palavras | nada | mudar a ideia enquanto é de graça |
| 2. Uma imagem por tomada | uma imagem de cada tomada, de um modelo de imagem barato | poucos créditos por imagem | se o visual, as pessoas e o lugar estão certos |
| 3. Uma tomada de teste | a tomada mais arriscada como vídeo curto, na menor resolução | o preço de uma tomada | se o movimento e o som funcionam |
| 4. O resto | as outras tomadas, e a resolução final se você quiser | o total que você aprovou | — |

Antes de cada passo a skill mostra o preço do conector e espera o seu "ok"; depois, quanto custou e o total até ali.
Você escolhe uma vez por projeto o quanto ela pergunta: a cada passo, um "ok" para o total, ou um teto para a sessão
([modos](higgsfield-director/references/modes.md)). Para um prompt rápido ou uma imagem, o plano é o trabalho todo.

https://github.com/user-attachments/assets/95668b75-fac8-459f-b26f-211d8e396daa

Uma luta de 10 s feita assim: quatro imagens para escolher o visual (0,48 crédito), um rascunho (30) e o final em 1080p
(160). [Como foi feito](docs/demo/README.md).

## Por que usar

- **Nada é gasto de surpresa.** Toda geração é cotada antes e espera o seu "ok".
- **O erro aparece onde custa menos**: numa imagem, não no vídeo pronto.
- **O pedido continua seu.** Câmera, luz e receitas entram só quando você pede, ou para corrigir o que uma prévia mostrou.
- **Erros aparecem antes de qualquer crédito.** O `hfd.py validate`, offline e de graça, confere os limites do modelo,
  a continuidade entre tomadas e o eixo de 180°.
- **Preços de hoje, nunca velhos.** Nenhum preço fica escrito na skill; todo dia ela lê as cotações gratuitas do conector.
- **Leve.** Só a biblioteca padrão do Python, nada para instalar; os testes rodam a cada mudança, sem rede e sem créditos.

## Começo rápido

Requisitos: Claude Code e/ou Codex, Python 3.9+. Para gerar, uma conta no Higgsfield.

**1. Instale a skill** onde for usar. O `install.sh` faz o link da `higgsfield-director/` na pasta de skills do
projeto (`.claude/skills/` ou `.agents/skills/`), e ela só carrega nesse projeto; todas as sessões só a recebem com
`--scope user`. Ele pergunta quando os dois agentes estão instalados, nunca sobrescreve e diz como tirar o link
(`--dry-run` mostra o que ele faria).

```bash
git clone https://github.com/rniedson/hfd.git
H="$PWD/hfd"
cd /caminho/do/projeto
"$H/install.sh"
```

Ou como plugin (use o plugin ou o link, não os dois). O do Claude Code, para este projeto; o do Codex carrega em
todas as sessões do Codex:

```bash
claude plugin marketplace add rniedson/hfd --scope project && claude plugin install higgsfield-director@hfd --scope project
codex plugin marketplace add rniedson/hfd && codex plugin add higgsfield-director@hfd
```

**2. Conecte o Higgsfield** (opcional; sem ele a skill só planeja e entrega os prompts para colar no site):

| Agente | Como |
|---|---|
| Claude Code | ative o conector **Higgsfield** no claude.ai e abra uma sessão nova |
| Codex | `codex mcp add higgsfield --url https://mcp.higgsfield.ai/mcp` e depois `codex mcp login higgsfield` |

**3. Peça em linguagem natural**, ou chame pelo nome (`/higgsfield-director` no Claude Code, `$higgsfield-director` no
Codex):

```text
Escreve o prompt para um vídeo de 5 s de uma xícara de café fumegando, câmera se aproximando devagar. É para Reels.
Planeja um comercial de 3 tomadas no Higgsfield para um tênis branco, vertical, e me diz quanto custa. Não gere ainda.
Gerei no Kling uma moça andando e os pés deslizam no chão. Como corrijo o prompt?
```

## O que tem aqui

| | O que é |
|---|---|
| [`higgsfield-director/`](higgsfield-director/README.md) | a skill: o `SKILL.md`, os guias que ela lê um passo de cada vez, o `hfd.py`, modelos e testes. Também diz quais pedidos vão para outras skills |
| [Manual ilustrado](docs/manual/README.md) | 11 partes e 185 imagens esquemáticas sobre câmera, lentes, luz, estilos, som e continuidade |
| [Exemplos](docs/examples.md) | execuções reais dos modelos de projeto: uma tomada compilada, um orçamento, um erro de continuidade, câmera, óptica |
| [Casos](docs/showcases/README.md) | o que a skill fez em pedidos reais, com os créditos gastos |
| [`blocking-studio/`](blocking-studio/README.md) | storyboards 3D animados com manequins cinza, com mãos procedurais que fazem poses, para planejar uma tomada antes de gastar créditos |
| [Qualidade](docs/quality.md) | testes, testes de roteamento e propriedades de segurança, com os resultados |
| [CHANGELOG](CHANGELOG.md) · [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) · [PRIVACY](PRIVACY.md) · [TERMS](TERMS.md) | mudanças, como contribuir, como relatar um problema, o que a skill faz com os dados, os termos de uso (em inglês) |

## Ampliação local

Gere em 480p ou 720p, aprove o take e amplie aqui até o tamanho de entrega, sem créditos. O `hfd.py upscale` faz
isso com o ampliador por IA quando ele está instalado, e com Lanczos quando não está, dizendo qual rodou. O
`budget --routes` compara esse caminho com gerar direto na resolução de entrega e com o ampliador pago do Higgsfield.
O `compare` e o `upscale-page` levam o resultado à página de revisão, para você julgar olhando. Os programas são
instalados à parte ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md), em inglês); os guias são o
[fluxo §8](higgsfield-director/references/workflow.md) e a [qualidade](higgsfield-director/references/quality.md).

Medido em 01/12/2026 num Apple M1 (8 GB) com o
[`upscale_bench.py`](higgsfield-director/scripts/upscale_bench.py), em clipes sintéticos de 48 quadros. Todas as
conferências passaram, e tamanhos e contagens de quadros bateram entre a origem e a saída:

| Caso | Lanczos | IA (`realesr-animevideov3`) | IA, pico de memória |
|---|---|---|---|
| 480p → 1080p, paisagem e retrato | 0,05 s por quadro | 0,65–0,71 s por quadro | 0,6–0,8 GB |
| 720p → 1080p, paisagem e retrato | 0,05 s por quadro | 1,27–1,29 s por quadro | 0,7–0,8 GB |
| 1080p → 2160p, paisagem | 0,17 s por quadro | 3,7 s por quadro | 1,0 GB |

O que mostrou olhar os quadros:
- **Bordas e padrões finos:** a IA deixou mais limpos que o Lanczos.
- **Grão:** a IA apagou.
- **Texto pequeno:** a partir de 480p, a IA **reescreveu dígitos de uns 6 px de altura**, que o Lanczos deixou moles
  mas certos. A partir de 1080p, os mesmos dígitos saíram certos nos dois.

Texto pequeno e grão são as primeiras coisas a conferir antes de entregar uma ampliação por IA. Ainda não testado:
pessoas reais, rostos e mãos, logos reais, Macs Intel, Linux e Windows.

## Qualidade

```bash
cd higgsfield-director && python3 -m unittest discover -s tests -v
cd .. && python3 tools/check_repo.py
```

O `hfd.py` não acessa a rede e não tem dependências; só o `hfd.py upscale` e o `compare` rodam outros programas (o
FFmpeg e, no `upscale`, um ampliador por IA se estiver instalado) na máquina do operador. Nada é gerado sem o total
cotado e um "ok" explícito, e um "ok" nunca vale para o pedido seguinte. Rosto ou voz de pessoa real só com
consentimento declarado pelo operador. Resultados e a lista completa: [docs/quality.md](docs/quality.md).

## Aviso

- **Não é um produto oficial do Higgsfield.** Projeto independente de Robson Niedson; "Higgsfield" só diz com qual
  serviço a skill funciona.
- **Os créditos são seus.** Toda geração roda na sua conta do Higgsfield; você responde pelo que aprova.
- **O suporte é separado.** Conta, créditos, cobrança e o conector são do Higgsfield; as issues aqui tratam só da
  skill e desta documentação.
- **Nada vem para este projeto.** A skill não tem telemetria nem servidor próprio. O que sai do seu computador vai
  para o provedor do seu agente e, na sua conta, para o Higgsfield ([PRIVACY.md](PRIVACY.md), em inglês).
- **Sem garantia**, como diz a [Licença MIT](LICENSE). Modelos e preços mudam: o catálogo ao vivo e as cotações do
  próprio Higgsfield sempre valem mais.

## Licença

Código e texto da skill: [MIT](LICENSE), © 2026 Robson Niedson. O manual ilustrado, o emblema e o ícone do plugin,
feito a partir dele: [CC BY-SA 4.0](docs/manual/LICENSE-DOCS.md). O demo, as imagens de referência e os manequins têm
a licença registrada na própria pasta. Higgsfield, Kling, Seedance, Veo e outros nomes são marcas dos seus donos.
A ampliação local em construção usa programas que o operador instala à parte, nenhum incluído aqui: as licenças e
como instalá-los estão em [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) (em inglês).
