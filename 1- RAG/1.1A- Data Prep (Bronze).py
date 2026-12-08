# Databricks notebook source
# MAGIC %run ../Includes/Lab_Setup

# COMMAND ----------

assert course.schema == "gitfacil", "STOP: no estás en el esquema de GitFácil"
print("OK, trabajando en:", course.catalog, course.schema)

# COMMAND ----------

datasource = f'{course.dataset_volume}/docs'
print(datasource)

# COMMAND ----------

from pyspark.sql.functions import current_timestamp

docs_raw_df = (spark.read.format("binaryfile")
                .load(datasource)
                .withColumn("ingestion_time", current_timestamp()))

display(docs_raw_df.orderBy("length"))

# COMMAND ----------

docs_raw_df.write.mode("overwrite").saveAsTable("bronze_docs_raw")

# COMMAND ----------

spark.sql("SELECT COUNT(*) AS total_pdfs FROM bronze_docs_raw").show()
display(spark.sql("SELECT path, length FROM bronze_docs_raw ORDER BY path"))