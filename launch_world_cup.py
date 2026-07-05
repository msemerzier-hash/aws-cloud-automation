import boto3

# 1. Connect to the AWS EC2 service
ec2_client = boto3.client('ec2', region_name='us-east-1')
ec2_resource = boto3.resource('ec2', region_name='us-east-1')

print("Starting World Cup server deployment...")

# 2. Define the Linux "User Data" script to build the website on boot
user_data_script = """#!/bin/bash
# Update the Linux system packages
yum update -y

# Install Apache Web Server
yum install -y httpd

# Start Apache and make sure it turns on if the server reboots
systemctl start httpd
systemctl enable httpd

# Create the World Cup HTML homepage
cat <<EOF > /var/www/html/index.html
<!DOCTYPE html>
<html>
<head>
    <title>FIFA World Cup 2026 Hub</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; background-color: #f4f4f4; padding: 50px; }
        h1 { color: #003366; font-size: 3em; }
        .container { background: white; padding: 30px; border-radius: 10px; box-shadow: 0px 0px 15px rgba(0,0,0,0.1); display: inline-block; }
        .highlight { color: #d9534f; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>⚽ FIFA World Cup 2026 ⚽</h1>
        <p style="font-size: 1.3em;">Welcome to your automated AWS cloud landing page!</p>
        <p>The tournament is officially underway across <span class="highlight">the United States, Canada, and Mexico</span>.</p>
        <hr>
        <p style="color: #555;">Server Status: Active | Deployed via Python Automation</p>
    </div>
</body>
</html>
EOF
"""

# 3. Create a unique Security Group for web traffic
group_name = 'world-cup-web-sg'
try:
    sg = ec2_resource.create_security_group(
        GroupName=group_name,
        Description='Allow HTTP and SSH traffic'
    )
    # Open Port 80 for the world to see the webpage, and Port 22 for SSH
    sg.authorize_ingress(
        IpPermissions=[
            {'IpProtocol': 'tcp', 'FromPort': 80, 'ToPort': 80, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]},
            {'IpProtocol': 'tcp', 'FromPort': 22, 'ToPort': 22, 'IpRanges': [{'CidrIp': '0.0.0.0/0'}]}
        ]
    )
    security_group_id = sg.id
    print(f"Created new Security Group: {security_group_id}")
except Exception as e:
    # If the group already exists, go look up its ID
    sg_info = ec2_client.describe_security_groups(GroupNames=[group_name])
    security_group_id = sg_info['SecurityGroups'][0]['GroupId']
    print(f"Using existing Security Group: {security_group_id}")

# 4. Launch the EC2 instance
# Note: ami-0c55b159cbfafe1f0 is the standard Amazon Linux 2023 AMI in us-east-1
instances = ec2_resource.create_instances(
    ImageId='ami-06067086cf86c58e6', 
    MinCount=1,
    MaxCount=1,
    InstanceType='t3.micro',
    SecurityGroupIds=[security_group_id],
    UserData=user_data_script,
    TagSpecifications=[{
        'ResourceType': 'instance',
        'Tags': [{'Key': 'Name', 'Value': 'WorldCup-WebServer'}]
    }]
)

new_instance = instances[0]
print("Deployment command sent successfully!")
print(f"Your Instance ID is: {new_instance.id}")
print("Waiting for server to spin up to grab the IP address...")

# 5. Wait for the server to run so we can print the website link
new_instance.wait_until_running()
new_instance.reload()
print(f"🚀 SUCCESS! Your website is live at: http://{new_instance.public_ip_address}")
