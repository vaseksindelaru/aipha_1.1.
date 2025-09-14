#!/usr/bin/env python3
"""
Atomic Update System for Build_Aipha_1.1
Implements the critical memory rules with permanent storage and atomic updates
"""

import json
import hashlib
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging
import yaml
from dataclasses import dataclass, asdict
from enum import Enum

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger(__name__)


class ChangeType(Enum):
    """Types of changes that can be applied"""
    MAJOR = "major"
    MINOR = "minor" 
    PATCH = "patch"
    EMERGENCY = "emergency"


class ApprovalStatus(Enum):
    """Status of change approval"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ROLLED_BACK = "rolled_back"


@dataclass
class ChangeProposal:
    """Represents a proposed change to the system"""
    change_id: str
    timestamp: str
    version: str
    author: str
    description: str
    justification: str
    files_affected: List[str]
    diff_content: str
    compatibility_check: str
    rollback_plan: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    approved_by: Optional[str] = None
    approval_timestamp: Optional[str] = None


@dataclass
class VersionInfo:
    """Version information for the system"""
    major: int
    minor: int
    patch: int
    build_timestamp: str
    
    def __str__(self):
        return f"{self.major}.{self.minor}.{self.patch}-{self.build_timestamp}"


class CriticalMemoryRules:
    """Implements the critical memory rules for permanent storage and atomic updates"""
    
    def __init__(self, storage_path: str = "."):
        self.storage_path = Path(storage_path)
        self.version_history_file = self.storage_path / "VERSION_HISTORY.json"
        self.global_state_file = self.storage_path / "global_state.json"
        self.action_history_file = self.storage_path / "action_history.json"
        self.dependencies_file = self.storage_path / "config" / "dependencies.lock.json"
        
        # Ensure directories exist
        (self.storage_path / "config").mkdir(exist_ok=True)
        (self.storage_path / "backups").mkdir(exist_ok=True)
        
        self.current_version = self._load_current_version()
        self._initialize_storage()
    
    def _initialize_storage(self):
        """Initialize storage files if they don't exist"""
        if not self.version_history_file.exists():
            self._create_version_history()
        if not self.global_state_file.exists():
            self._create_global_state()
        if not self.action_history_file.exists():
            self._create_action_history()
    
    def _create_version_history(self):
        """Create initial version history"""
        initial_version = {
            "version": str(self.current_version),
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "status": "active",
            "author": "System",
            "approved_by": "Developer",
            "changes": ["Initial system initialization"],
            "files_affected": ["all"],
            "compatibility_check": "passed",
            "rollback_available": False
        }
        
        with open(self.version_history_file, 'w') as f:
            json.dump([initial_version], f, indent=2)
    
    def _create_global_state(self):
        """Create initial global state"""
        global_state = {
            "version": str(self.current_version),
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "system_status": "active",
            "components": {
                "redesign_helper": "operational",
                "context_sentinel": "operational",
                "change_proposer": "ready",
                "proposal_evaluator": "ready",
                "codecraft_sage": "ready",
                "meta_improver": "ready"
            },
            "latest_proposal": None,
            "proposal_evaluation": None,
            "implementation_details": None,
            "integration_status": None
        }
        
        with open(self.global_state_file, 'w') as f:
            json.dump(global_state, f, indent=2)
    
    def _create_action_history(self):
        """Create initial action history"""
        initial_action = {
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "action": "System: CriticalMemoryRules initialized",
            "agent": "System",
            "component": "critical_memory_rules",
            "status": "success",
            "details": {
                "message": "Critical memory rules system initialized",
                "version": str(self.current_version)
            }
        }
        
        with open(self.action_history_file, 'w') as f:
            json.dump([initial_action], f, indent=2)
    
    def _load_current_version(self) -> VersionInfo:
        """Load the current version from version history"""
        if self.version_history_file.exists():
            with open(self.version_history_file, 'r') as f:
                history = json.load(f)
                if history:
                    latest = history[-1]
                    version_str = latest["version"].split('-')[0]
                    major, minor, patch = map(int, version_str.split('.'))
                    build_timestamp = latest["timestamp"]
                    return VersionInfo(major, minor, patch, build_timestamp)
        
        # Default initial version
        return VersionInfo(1, 1, 0, datetime.utcnow().isoformat() + 'Z')
    
    def create_change_proposal(self, 
                             description: str,
                             justification: str,
                             files_affected: List[str],
                             diff_content: str,
                             author: str,
                             compatibility_check: str = "passed",
                             rollback_plan: str = "Revert to previous version") -> ChangeProposal:
        """Create a new change proposal"""
        
        # Generate unique change ID
        change_id = hashlib.md5(f"{description}{datetime.utcnow().isoformat()}".encode()).hexdigest()[:8]
        
        # Increment version
        new_version = VersionInfo(
            self.current_version.major,
            self.current_version.minor,
            self.current_version.patch + 1,
            datetime.utcnow().isoformat() + 'Z'
        )
        
        proposal = ChangeProposal(
            change_id=change_id,
            timestamp=datetime.utcnow().isoformat() + 'Z',
            version=str(new_version),
            author=author,
            description=description,
            justification=justification,
            files_affected=files_affected,
            diff_content=diff_content,
            compatibility_check=compatibility_check,
            rollback_plan=rollback_plan
        )
        
        logger.info(f"Change proposal created: {change_id} - {description}")
        self._record_action(f"ChangeProposal: Proposal '{change_id}' created")
        
        return proposal
    
    def approve_change(self, proposal: ChangeProposal, approved_by: str) -> bool:
        """Approve a change proposal"""
        if proposal.status != ApprovalStatus.PENDING:
            logger.error(f"Proposal {proposal.change_id} is not pending approval")
            return False
        
        proposal.status = ApprovalStatus.APPROVED
        proposal.approved_by = approved_by
        proposal.approval_timestamp = datetime.utcnow().isoformat() + 'Z'
        
        logger.info(f"Change proposal approved: {proposal.change_id} by {approved_by}")
        self._record_action(f"Approval: Proposal '{proposal.change_id}' approved by {approved_by}")
        
        return True
    
    def reject_change(self, proposal: ChangeProposal, rejected_by: str, reason: str) -> bool:
        """Reject a change proposal"""
        if proposal.status != ApprovalStatus.PENDING:
            logger.error(f"Proposal {proposal.change_id} is not pending approval")
            return False
        
        proposal.status = ApprovalStatus.REJECTED
        proposal.approved_by = rejected_by
        proposal.approval_timestamp = datetime.utcnow().isoformat() + 'Z'
        
        logger.info(f"Change proposal rejected: {proposal.change_id} by {rejected_by} - {reason}")
        self._record_action(f"Rejection: Proposal '{proposal.change_id}' rejected by {rejected_by} - {reason}")
        
        return True
    
    def apply_atomic_update(self, proposal: ChangeProposal) -> bool:
        """Apply an approved change using atomic update protocol"""
        if proposal.status != ApprovalStatus.APPROVED:
            logger.error(f"Cannot apply unapproved proposal: {proposal.change_id}")
            return False
        
        try:
            # Create backup
            self._create_backup()
            
            # Apply the change (in a real implementation, this would modify files)
            logger.info(f"Applying atomic update: {proposal.change_id}")
            logger.info(f"Files affected: {', '.join(proposal.files_affected)}")
            logger.info(f"Change description: {proposal.description}")
            
            # Update version history
            self._update_version_history(proposal)
            
            # Update current version
            self.current_version = VersionInfo(
                int(proposal.version.split('.')[0]),
                int(proposal.version.split('.')[1]),
                int(proposal.version.split('.')[2].split('-')[0]),
                proposal.timestamp
            )
            
            # Record successful application
            self._record_action(f"AtomicUpdate: Proposal '{proposal.change_id}' applied successfully")
            
            logger.info(f"Atomic update completed: {proposal.change_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to apply atomic update: {e}")
            self._record_action(f"Error: Failed to apply proposal '{proposal.change_id}' - {e}")
            return False
    
    def _create_backup(self):
        """Create a backup of current state"""
        backup_timestamp = datetime.utcnow().isoformat() + 'Z'
        backup_dir = self.storage_path / "backups" / backup_timestamp.replace(':', '-')
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Backup key files
        files_to_backup = [
            self.version_history_file,
            self.global_state_file,
            self.action_history_file
        ]
        
        for file_path in files_to_backup:
            if file_path.exists():
                backup_path = backup_dir / file_path.name
                with open(file_path, 'r') as src, open(backup_path, 'w') as dst:
                    dst.write(src.read())
        
        logger.info(f"Backup created: {backup_dir}")
        self._record_action(f"Backup: System state backed up to {backup_dir}")
    
    def _update_version_history(self, proposal: ChangeProposal):
        """Update version history with new change"""
        version_entry = {
            "version": proposal.version,
            "timestamp": proposal.timestamp,
            "status": "active",
            "author": proposal.author,
            "approved_by": proposal.approved_by,
            "changes": [proposal.description],
            "files_affected": proposal.files_affected,
            "compatibility_check": proposal.compatibility_check,
            "rollback_available": True,
            "change_id": proposal.change_id
        }
        
        # Load existing history
        history = []
        if self.version_history_file.exists():
            with open(self.version_history_file, 'r') as f:
                history = json.load(f)
        
        # Add new entry
        history.append(version_entry)
        
        # Save updated history
        with open(self.version_history_file, 'w') as f:
            json.dump(history, f, indent=2)
        
        logger.info(f"Version history updated: {proposal.version}")
    
    def _record_action(self, action_description: str):
        """Record an action in the action history"""
        action = {
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "action": action_description,
            "agent": "CriticalMemoryRules",
            "component": "atomic_update_system",
            "status": "success"
        }
        
        # Load existing history
        history = []
        if self.action_history_file.exists():
            with open(self.action_history_file, 'r') as f:
                history = json.load(f)
        
        # Add new action
        history.append(action)
        
        # Save updated history
        with open(self.action_history_file, 'w') as f:
            json.dump(history, f, indent=2)
    
    def get_version_history(self) -> List[Dict[str, Any]]:
        """Get complete version history"""
        if self.version_history_file.exists():
            with open(self.version_history_file, 'r') as f:
                return json.load(f)
        return []
    
    def get_action_history(self) -> List[Dict[str, Any]]:
        """Get complete action history"""
        if self.action_history_file.exists():
            with open(self.action_history_file, 'r') as f:
                return json.load(f)
        return []
    
    def get_current_version(self) -> str:
        """Get current version string"""
        return str(self.current_version)
    
    def verify_system_integrity(self) -> bool:
        """Verify system integrity and compliance"""
        try:
            # Check all required files exist
            required_files = [
                self.version_history_file,
                self.global_state_file,
                self.action_history_file
            ]
            
            for file_path in required_files:
                if not file_path.exists():
                    logger.error(f"Missing required file: {file_path}")
                    return False
            
            # Validate version history format
            version_history = self.get_version_history()
            if not version_history:
                logger.error("Version history is empty")
                return False
            
            # Check latest version consistency
            latest_version = version_history[-1]
            if latest_version.get("status") != "active":
                logger.error("Latest version is not active")
                return False
            
            logger.info("System integrity verified")
            return True
            
        except Exception as e:
            logger.error(f"System integrity check failed: {e}")
            return False


# Example usage and testing
if __name__ == "__main__":
    # Initialize the system
    system = CriticalMemoryRules()
    
    print(f"Current version: {system.get_current_version()}")
    print(f"System integrity: {system.verify_system_integrity()}")
    
    # Create a test change proposal
    proposal = system.create_change_proposal(
        description="Add testing documentation to Build_Aipha_1.1 guide",
        justification="Enhance guide with comprehensive testing procedures",
        files_affected=["Build_Aipha_1.1.md"],
        diff_content="Testing section addition with code examples",
        author="TestSystem"
    )
    
    print(f"Created proposal: {proposal.change_id}")
    
    # Simulate approval
    system.approve_change(proposal, "Developer")
    print(f"Proposal approved by: {proposal.approved_by}")
    
    # Apply the atomic update
    success = system.apply_atomic_update(proposal)
    print(f"Atomic update successful: {success}")
    
    # Show version history
    version_history = system.get_version_history()
    print(f"Version history entries: {len(version_history)}")
    
    # Show action history
    action_history = system.get_action_history()
    print(f"Action history entries: {len(action_history)}")
    
    print(f"Final version: {system.get_current_version()}")
    print(f"Final integrity: {system.verify_system_integrity()}")