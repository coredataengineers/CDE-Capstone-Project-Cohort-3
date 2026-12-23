# Create a role that Snowflake can use to read our S3 files.
resource "aws_iam_role" "snowflake_s3" {
  name        = "cdebite-snowflake-s3-read-role"
  description = "Allows authorized Snowflake access to CDEBite S3 files"

  # Decide who is allowed to use this role.
  assume_role_policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Effect = "Allow"

        # Trust Snowflake's AWS identity.
        Principal = {
          AWS = var.snowflake_iam_user_arn
        }

        # Allow Snowflake to request temporary credentials.
        Action = "sts:AssumeRole"

        # Check that Snowflake supplies the correct external ID.
        Condition = {
          StringEquals = {
            "sts:ExternalId" = var.snowflake_external_id
          }
        }
      }
    ]
  })
}

# Decide what Snowflake is allowed to do in S3.
resource "aws_iam_role_policy" "snowflake_s3_read" {
  name = "cdebite-snowflake-s3-read-policy"

  # Attach the permissions policy to our existing IAM role.
  role = aws_iam_role.snowflake_s3.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        # Allow Snowflake to identify the bucket's region.
        Effect   = "Allow"
        Action   = "s3:GetBucketLocation"
        Resource = aws_s3_bucket.raw_data.arn
      },
      {
        # Allow Snowflake to discover authorized data files.
        Effect   = "Allow"
        Action   = "s3:ListBucket"
        Resource = aws_s3_bucket.raw_data.arn

        Condition = {
          StringLike = {
            "s3:prefix" = [
              "postgres/",
              "postgres/*",
              "google_sheets/",
              "google_sheets/*",
              "s3/",
              "s3/*",
              "_checks/s3_loader/",
              "_checks/s3_loader/*"
            ]
          }
        }
      },
      {
        # Allow Snowflake to read authorized data files.
        Effect = "Allow"

        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]

        Resource = [
          "${aws_s3_bucket.raw_data.arn}/postgres/*",
          "${aws_s3_bucket.raw_data.arn}/google_sheets/*",
          "${aws_s3_bucket.raw_data.arn}/s3/*",
          "${aws_s3_bucket.raw_data.arn}/_checks/s3_loader/*"
        ]
      }
    ]
  })
}