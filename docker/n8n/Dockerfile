# Apresentação final — João Pedro Jacob · 26E3_5
# n8n com os workflows do TP5 e o chat de perguntas da apresentação. As credenciais são criadas na subida a partir do ambiente (iniciar.sh).
# Construir da raiz do repositório: docker build -f docker/n8n/Dockerfile .
FROM n8nio/n8n:2.43.8

COPY workflows/tp5_tratamento_de_erros.json workflows/tp5_subworkflow_executar_tarefa.json workflows/tp5_pipeline_principal.json workflows/apresentacao_chat_perguntas.json /opt/finance/workflows/
COPY --chmod=755 docker/n8n/iniciar.sh /iniciar.sh

ENTRYPOINT ["/iniciar.sh"]
