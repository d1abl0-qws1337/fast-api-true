import os
from datetime import datetime, timedelta
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    from_unixtime,
    unix_timestamp,
    avg,
    count,
    lit,
    to_timestamp,
)
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType


def create_spark_session(app_name: str = "LogAggregator") -> SparkSession:
    return (
        SparkSession.builder.appName(app_name)
        .config("spark.jars.packages", "org.apache.hadoop:hadoop-aws:3.3.4,org.postgresql:postgresql:42.7.0")
        .config("spark.hadoop.fs.s3a.endpoint", os.getenv("MINIO_ENDPOINT", "http://minio:9000"))
        .config("spark.hadoop.fs.s3a.access.key", os.getenv("MINIO_ACCESS_KEY", "minioadmin"))
        .config("spark.hadoop.fs.s3a.secret.key", os.getenv("MINIO_SECRET_KEY", "minioadmin123"))
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .getOrCreate()
    )


def read_logs(spark: SparkSession, bucket: str, date: str) -> None:
    path = f"s3a://{bucket}/{date}/*.json"
    return spark.read.json(path)


def aggregate_metrics(df, date: str) -> None:
    df_filtered = df.filter(col("event_type") == "search")

    hourly_metrics = (
        df_filtered.withColumn("hour", from_unixtime(unix_timestamp(to_timestamp(col("timestamp"))), "yyyy-MM-dd HH:00"))
        .groupBy("hour")
        .agg(
            count("*").alias("total_requests"),
            avg(col("payload.response_time_ms")).alias("avg_response_time_ms"),
        )
        .withColumn("date", lit(date))
        .withColumn("created_at", lit(datetime.utcnow().isoformat()))
    )

    return hourly_metrics


def write_to_postgres(df, table: str) -> None:
    (
        df.write.format("jdbc")
        .option("url", f"jdbc:postgresql://{os.getenv('POSTGRES_HOST', 'postgres')}:5432/{os.getenv('POSTGRES_DB', 'docsearch_analytics')}")
        .option("dbtable", table)
        .option("user", os.getenv("POSTGRES_USER", "docsearch"))
        .option("password", os.getenv("POSTGRES_PASSWORD", "docsearch_pass_2024"))
        .option("driver", "org.postgresql.Driver")
        .mode("append")
        .save()
    )


def main():
    spark = create_spark_session()

    date = datetime.utcnow().strftime("%Y-%m-%d")
    bucket = os.getenv("LOGS_BUCKET", "system-logs")
    table = os.getenv("METRICS_TABLE", "daily_metrics")

    try:
        df = read_logs(spark, bucket, date)

        if df.isEmpty():
            print(f"No logs found for {date}")
            return

        metrics = aggregate_metrics(df, date)

        write_to_postgres(metrics, table)

        print(f"Successfully wrote metrics for {date}")

    except Exception as e:
        print(f"Error processing logs: {e}")
        raise

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
