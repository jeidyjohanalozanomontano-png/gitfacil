# Databricks notebook source
# MAGIC %pip install --quiet --upgrade langchain_text_splitters
# MAGIC %restart_python

# COMMAND ----------

# MAGIC %run ../Includes/Lab_Setup

# COMMAND ----------

assert course.schema == "gitfacil", "STOP: no estás en el esquema de GitFácil"
print("OK, trabajando en:", course.catalog, course.schema)

# COMMAND ----------

silver_df = spark.read.table("silver_docs_parsed")
display(silver_df)

# COMMAND ----------

from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 1500
CHUNK_OVERLAP = 150

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n== page ==\n", "== page ==", "\n\n", "\n", " ", ""]
)

def chunk_text(text):
    chunks = []
    if isinstance(text, str) and text.strip():
        for c in splitter.split_text(text):
            if c and c.strip():
                chunks.append(c)
    return chunks

# COMMAND ----------

doc = spark.sql("""
  SELECT plain_text FROM silver_docs_parsed
  WHERE path LIKE '%ProGit_07_RamificarFusionar%'
""").first()[0]
chunks = chunk_text(doc)
print(f'Number of chunks: {len(chunks)}')
chunks[:2]

# COMMAND ----------

from typing import Iterator
from pyspark.sql.functions import pandas_udf, explode
import pandas as pd

@pandas_udf("array<string>")
def get_chunks(batch_iter: Iterator[pd.Series]) -> Iterator[pd.Series]:
    for s in batch_iter:
        yield s.apply(chunk_text)

df_chunks = (silver_df.withColumn("chunk", explode(get_chunks("plain_text")))
                                        .select("path", "chunk")

            )

display(df_chunks)

# COMMAND ----------

from pyspark.sql.functions import monotonically_increasing_id

df_chunks = df_chunks.withColumn("id", monotonically_increasing_id())

df_chunks.write.mode("overwrite").saveAsTable("gold_docs_chunked")

# COMMAND ----------

display(spark.sql("""
  SELECT element_at(split(path, '/'), -1) AS documento,
         COUNT(*) AS fragmentos,
         MIN(LENGTH(chunk)) AS min_caracteres,
         MAX(LENGTH(chunk)) AS max_caracteres
  FROM gold_docs_chunked
  GROUP BY 1
  ORDER BY 1
"""))