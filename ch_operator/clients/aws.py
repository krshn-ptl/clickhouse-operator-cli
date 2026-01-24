"""AWS client for S3 backup operations with dry-run support."""

import logging
from typing import Optional, Dict, Any, List
import boto3
from botocore.exceptions import ClientError

from ch_operator.common.errors import AWSError
from ch_operator.common.retry import retry_aws_operation
from ch_operator.common.dry_run import check_dry_run

logger = logging.getLogger(__name__)


class AWSClient:
    """AWS client for S3 backup operations."""
    
    def __init__(self, region: Optional[str] = None, access_key: Optional[str] = None, secret_key: Optional[str] = None):
        """
        Initialize AWS client.
        
        Args:
            region: AWS region
            access_key: AWS access key (optional, uses credentials chain if not provided)
            secret_key: AWS secret key (optional)
        """
        self.region = region or "us-east-1"
        self._s3_client: Optional[boto3.client] = None
        
        if access_key and secret_key:
            self._s3_client = boto3.client(
                's3',
                region_name=self.region,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key
            )
        else:
            # Use default credentials chain
            self._s3_client = boto3.client('s3', region_name=self.region)
    
    @retry_aws_operation()
    def upload_file(self, local_path: str, bucket: str, s3_key: str, dry_run: bool = False) -> None:
        """
        Upload file to S3.
        
        Args:
            local_path: Local file path
            bucket: S3 bucket name
            s3_key: S3 object key
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(dry_run, "upload_file", local_path=local_path, bucket=bucket, s3_key=s3_key)
            return
        
        try:
            self._s3_client.upload_file(local_path, bucket, s3_key)
            logger.info(f"Uploaded {local_path} to s3://{bucket}/{s3_key}")
        except ClientError as e:
            raise AWSError(f"Failed to upload file to S3: {e}")
    
    @retry_aws_operation()
    def download_file(self, bucket: str, s3_key: str, local_path: str, dry_run: bool = False) -> None:
        """
        Download file from S3.
        
        Args:
            bucket: S3 bucket name
            s3_key: S3 object key
            local_path: Local file path
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(dry_run, "download_file", bucket=bucket, s3_key=s3_key, local_path=local_path)
            return
        
        try:
            self._s3_client.download_file(bucket, s3_key, local_path)
            logger.info(f"Downloaded s3://{bucket}/{s3_key} to {local_path}")
        except ClientError as e:
            raise AWSError(f"Failed to download file from S3: {e}")
    
    @retry_aws_operation()
    def list_objects(self, bucket: str, prefix: str = "", dry_run: bool = False) -> List[Dict[str, Any]]:
        """
        List objects in S3 bucket.
        
        Args:
            bucket: S3 bucket name
            prefix: Object key prefix
            dry_run: If True, log but don't execute
            
        Returns:
            List of object metadata
        """
        if dry_run:
            check_dry_run(dry_run, "list_objects", bucket=bucket, prefix=prefix)
            return []
        
        try:
            response = self._s3_client.list_objects_v2(Bucket=bucket, Prefix=prefix)
            objects = []
            for obj in response.get('Contents', []):
                objects.append({
                    "key": obj['Key'],
                    "size": obj['Size'],
                    "last_modified": obj['LastModified'].isoformat(),
                    "etag": obj['ETag']
                })
            return objects
        except ClientError as e:
            raise AWSError(f"Failed to list objects in S3: {e}")
    
    @retry_aws_operation()
    def delete_object(self, bucket: str, s3_key: str, dry_run: bool = False) -> None:
        """
        Delete object from S3.
        
        Args:
            bucket: S3 bucket name
            s3_key: S3 object key
            dry_run: If True, log but don't execute
        """
        if dry_run:
            check_dry_run(dry_run, "delete_object", bucket=bucket, s3_key=s3_key)
            return
        
        try:
            self._s3_client.delete_object(Bucket=bucket, Key=s3_key)
            logger.info(f"Deleted s3://{bucket}/{s3_key}")
        except ClientError as e:
            raise AWSError(f"Failed to delete object from S3: {e}")
    
    @retry_aws_operation()
    def get_object_metadata(self, bucket: str, s3_key: str, dry_run: bool = False) -> Optional[Dict[str, Any]]:
        """
        Get object metadata.
        
        Args:
            bucket: S3 bucket name
            s3_key: S3 object key
            dry_run: If True, log but don't execute
            
        Returns:
            Object metadata or None
        """
        if dry_run:
            check_dry_run(dry_run, "get_object_metadata", bucket=bucket, s3_key=s3_key)
            return None
        
        try:
            response = self._s3_client.head_object(Bucket=bucket, Key=s3_key)
            return {
                "key": s3_key,
                "size": response['ContentLength'],
                "last_modified": response['LastModified'].isoformat(),
                "etag": response['ETag'],
                "content_type": response.get('ContentType'),
                "metadata": response.get('Metadata', {})
            }
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                return None
            raise AWSError(f"Failed to get object metadata: {e}")

