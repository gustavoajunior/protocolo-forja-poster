# Protocolo Forja — Publicador Automático de Carrossel

Publica carrosséis no Instagram automaticamente, em horários agendados,
usando a API oficial do Instagram (Meta Graph API) + GitHub Actions (grátis).

---

## Passo 1 — Preparar a conta do Instagram

1. Confirme que sua conta é **Creator ou Business** (você já confirmou que sim ✅)
2. Vá em **Configurações do Instagram → Contas conectadas** e conecte a uma
   **Página do Facebook** (crie uma página nova se não tiver — pode ser só
   com o nome "Protocolo Forja", não precisa ser pública/divulgada)

## Passo 2 — Criar o App no Meta for Developers

1. Acesse https://developers.facebook.com/apps e clique em **Criar App**
2. Tipo de app: **Empresa**
3. Depois de criado, adicione o produto **Instagram Graph API** ao app
4. Em **Ferramentas → Explorador da API Graph**, selecione seu app

## Passo 3 — Pegar o ID da conta do Instagram (IG_USER_ID)

1. No Explorador da API Graph, faça uma chamada GET para:
   `me/accounts` (isso lista suas Páginas do Facebook)
2. Pegue o `id` da Página conectada
3. Depois faça GET para: `{id-da-pagina}?fields=instagram_business_account`
4. O `id` retornado dentro de `instagram_business_account` é o seu **IG_USER_ID**

## Passo 4 — Gerar o Access Token de longa duração

1. No Explorador da API Graph, gere um **token de usuário** com as permissões:
   `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, `pages_show_list`
2. Esse token dura só 1 hora. Troque ele por um **long-lived token** (60 dias)
   fazendo uma chamada para:
   ```
   GET https://graph.facebook.com/v21.0/oauth/access_token
     ?grant_type=fb_exchange_token
     &client_id={seu-app-id}
     &client_secret={seu-app-secret}
     &fb_exchange_token={token-de-1-hora}
   ```
3. Guarde esse token — ele é o seu **IG_ACCESS_TOKEN**

⚠️ **Importante:** esse token expira a cada 60 dias. Você vai precisar repetir
o passo 4 periodicamente (posso te lembrar disso, ou automatizamos a renovação
depois — é um passo a mais que fica pra uma v2 da ferramenta).

## Passo 5 — Subir este projeto pro GitHub

1. Crie um repositório novo no GitHub (pode ser público — as imagens do
   carrossel precisam ficar acessíveis publicamente por URL pra API do
   Instagram conseguir buscá-las; se preferir privado, me avise que ajusto
   o script pra usar outro serviço de hospedagem de imagem)
2. Suba todos os arquivos desta pasta pro repositório

## Passo 6 — Configurar os Secrets no GitHub

No repositório: **Settings → Secrets and variables → Actions → New repository secret**

Adicione dois secrets:
- `IG_USER_ID` → o ID que você pegou no Passo 3
- `IG_ACCESS_TOKEN` → o token que você gerou no Passo 4

## Passo 7 — Adicionar posts na fila

Pra cada post novo:
1. Crie uma pasta dentro de `queue/pending/` (ex: `2026-08-12_post02`)
2. Coloque as imagens do carrossel numeradas (`1.jpg`, `2.jpg`, ...)
3. Crie um `manifest.json` igual ao exemplo em `queue/pending/2026-08-10_post01/`,
   listando as imagens na ordem certa e a legenda
4. Suba (`git push`) — pronto, ela entra na fila

O script sempre publica a pasta **mais antiga** (ordem alfabética) da fila,
uma por execução, e move ela pra `queue/published/` depois de postar.

## Horários configurados

Por padrão: **12h e 19h (horário de Brasília)**, todos os dias.
Pra mudar, edite os `cron` em `.github/workflows/post_carousel.yml`
(os horários lá estão em UTC — Brasília = UTC-3).

## Testar manualmente

Vá na aba **Actions** do repositório → **Publicar carrossel no Instagram** →
**Run workflow**. Isso publica o próximo post da fila imediatamente, sem
esperar o horário agendado — bom pra testar antes de confiar no automático.

---

## Sobre custo

GitHub Actions é **gratuito** para repositórios públicos (minutos ilimitados)
e tem uma cota generosa grátis mesmo em repositório privado. Esse projeto
roda bem dentro do plano gratuito.
