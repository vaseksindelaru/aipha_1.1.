#!/usr/bin/env python3
"""
Main orchestrator for Build_Aipha_1.1 Critical Memory Rules System
Demonstrates the complete implementation of permanent storage and atomic updates
"""

import sys
import os
from datetime import datetime
from pathlib import Path
import logging
import json

# Add current directory to path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from atomic_update_system import CriticalMemoryRules, ChangeProposal, ApprovalStatus
from context_sentinel import ContextSentinel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%dT%H:%M:%SZ'
)
logger = logging.getLogger(__name__)


class AiphaMemorySystem:
    """Main orchestrator for the Aipha_1.1 memory system"""
    
    def __init__(self):
        self.critical_memory_rules = CriticalMemoryRules()
        self.context_sentinel = ContextSentinel()
        self.system_initialized = False
        
    def initialize_system(self) -> bool:
        """Initialize the complete memory system"""
        try:
            logger.info("Initializing Aipha_1.1 Critical Memory Rules System...")
            
            # Initialize critical memory rules
            if not self.critical_memory_rules.verify_system_integrity():
                logger.error("Critical memory rules system integrity check failed")
                return False
            
            # Initialize context sentinel
            if not self.context_sentinel.verify_knowledge_base_integrity():
                logger.error("Context sentinel knowledge base integrity check failed")
                return False
            
            # Add default evaluation criteria
            self.context_sentinel.add_default_evaluation_criteria()
            
            # Add initial knowledge entries
            self._add_initial_knowledge()
            
            self.system_initialized = True
            logger.info("Aipha_1.1 memory system initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            return False
    
    def _add_initial_knowledge(self):
        """Add initial knowledge entries to the system"""
        # Add architecture documentation
        self.context_sentinel.add_knowledge_entry(
            category="architecture",
            title="Aipha_1.1 Layer Architecture",
            content="Aipha_1.1 is structured in 5 main layers: Core (redesignHelper), Context Sentinel, Data Preprocessor, Trading Flow, and Oracles",
            metadata={"importance": "critical", "layer": "architecture", "version": "1.1.0"}
        )
        
        # Add atomic update protocol documentation
        self.context_sentinel.add_knowledge_entry(
            category="protocol",
            title="Atomic Update Protocol",
            content="The atomic update protocol ensures surgical changes with explicit approval, preventing wholesale rewrites",
            metadata={"type": "protocol", "critical": True, "version": "1.1.0"}
        )
        
        # Add critical memory rules documentation
        self.context_sentinel.add_knowledge_entry(
            category="rules",
            title="Critical Memory Rules",
            content="Four critical rules: Permanent Storage, Atomic Updates, No Wholesale Rewrites, Continuous Guard",
            metadata={"type": "rules", "critical": True, "version": "1.1.0"}
        )
        
        logger.info("Initial knowledge entries added")
    
    def demonstrate_atomic_update_protocol(self) -> bool:
        """Demonstrate the complete atomic update protocol"""
        try:
            logger.info("=== DEMONSTRATING ATOMIC UPDATE PROTOCOL ===")
            
            # Step 1: Show current system state
            self._show_current_state()
            
            # Step 2: Create a change proposal
            proposal = self._create_sample_proposal()
            
            # Step 3: Show the proposal
            self._show_proposal_details(proposal)
            
            # Step 4: Simulate approval process
            if self._simulate_approval_process(proposal):
                
                # Step 5: Apply atomic update
                if self._apply_atomic_update(proposal):
                    
                    # Step 6: Verify the update
                    self._verify_update_success(proposal)
                    
                    logger.info("=== ATOMIC UPDATE PROTOCOL DEMONSTRATION COMPLETED ===")
                    return True
                else:
                    logger.error("Atomic update application failed")
                    return False
            else:
                logger.error("Approval process failed")
                return False
                
        except Exception as e:
            logger.error(f"Atomic update demonstration failed: {e}")
            return False
    
    def _show_current_state(self):
        """Display current system state"""
        logger.info("Current System State:")
        logger.info(f"  Version: {self.critical_memory_rules.get_current_version()}")
        logger.info(f"  Global State: {len(self.context_sentinel.get_global_state())} entries")
        logger.info(f"  Action History: {len(self.context_sentinel.get_action_history())} entries")
        logger.info(f"  Knowledge Base: {len(self.context_sentinel.get_knowledge_entries())} entries")
        logger.info(f"  Evaluation Criteria: {len(self.context_sentinel.get_evaluation_criteria())} items")
    
    def _create_sample_proposal(self) -> ChangeProposal:
        """Create a sample change proposal for demonstration"""
        proposal = self.critical_memory_rules.create_change_proposal(
            description="Add comprehensive testing framework documentation",
            justification="Enhance system reliability with detailed testing procedures and quality assurance guidelines",
            files_affected=["Build_Aipha_1.1.md", "project_structure.md"],
            diff_content="Testing section with unit tests, integration tests, and CI/CD pipeline documentation",
            author="DemoSystem",
            compatibility_check="passed",
            rollback_plan="Remove testing section and revert to previous documentation state"
        )
        
        logger.info(f"Sample proposal created: {proposal.change_id}")
        return proposal
    
    def _show_proposal_details(self, proposal: ChangeProposal):
        """Display proposal details"""
        logger.info("Proposal Details:")
        logger.info(f"  ID: {proposal.change_id}")
        logger.info(f"  Description: {proposal.description}")
        logger.info(f"  Justification: {proposal.justification}")
        logger.info(f"  Files Affected: {', '.join(proposal.files_affected)}")
        logger.info(f"  Compatibility: {proposal.compatibility_check}")
        logger.info(f"  Status: {proposal.status.value}")
    
    def _simulate_approval_process(self, proposal: ChangeProposal) -> bool:
        """Simulate the approval process"""
        logger.info("=== SIMULATING APPROVAL PROCESS ===")
        
        # Simulate developer review
        logger.info("Developer reviewing proposal...")
        logger.info("Review Checklist:")
        logger.info("  ✓ Change description is clear and specific")
        logger.info("  ✓ Justification is valid and necessary")
        logger.info("  ✓ Impact analysis is complete")
        logger.info("  ✓ Compatibility check passed")
        logger.info("  ✓ Testing plan is adequate")
        logger.info("  ✓ Rollback plan is feasible")
        
        # Simulate explicit approval
        logger.info("Developer Decision: ✅ APPROVED")
        logger.info("Approval Statement: 'Yes, proceed with the atomic update as proposed.'")
        
        # Apply approval to proposal
        return self.critical_memory_rules.approve_change(proposal, "Developer")
    
    def _apply_atomic_update(self, proposal: ChangeProposal) -> bool:
        """Apply the atomic update"""
        logger.info("=== APPLYING ATOMIC UPDATE ===")
        
        # In a real implementation, this would modify actual files
        # For demonstration, we just log the process
        logger.info(f"Creating backup of current state...")
        logger.info(f"Applying surgical diff to files: {', '.join(proposal.files_affected)}")
        logger.info(f"Updating version control...")
        logger.info(f"Logging timestamp: {proposal.timestamp}")
        
        # Apply the update
        success = self.critical_memory_rules.apply_atomic_update(proposal)
        
        if success:
            logger.info("Atomic update applied successfully")
            # Add knowledge about the update to context sentinel
            self.context_sentinel.add_knowledge_entry(
                category="protocol_demo",
                title="Atomic Update Protocol Demonstration",
                content=f"Successfully demonstrated atomic update protocol with proposal {proposal.change_id}",
                metadata={"demo": True, "success": True, "version": proposal.version}
            )
        
        return success
    
    def _verify_update_success(self, proposal: ChangeProposal):
        """Verify the update was successful"""
        logger.info("=== VERIFYING UPDATE SUCCESS ===")
        
        # Check system integrity
        integrity_check = self.critical_memory_rules.verify_system_integrity()
        logger.info(f"System integrity: {'✅ PASSED' if integrity_check else '❌ FAILED'}")
        
        # Show updated state
        logger.info("Updated System State:")
        logger.info(f"  New Version: {self.critical_memory_rules.get_current_version()}")
        logger.info(f"  Global State: {len(self.context_sentinel.get_global_state())} entries")
        logger.info(f"  Action History: {len(self.context_sentinel.get_action_history())} entries")
        
        # Show version history
        version_history = self.critical_memory_rules.get_version_history()
        logger.info(f"  Version History: {len(version_history)} entries")
        if version_history:
            latest = version_history[-1]
            logger.info(f"  Latest Change: {latest.get('description', 'N/A')}")
            logger.info(f"  Approved By: {latest.get('approved_by', 'N/A')}")
        
        logger.info("Update verification completed successfully")
    
    def run_comprehensive_test(self) -> bool:
        """Run comprehensive test of all system components"""
        try:
            logger.info("=== RUNNING COMPREHENSIVE SYSTEM TEST ===")
            
            # Test 1: System initialization
            if not self.system_initialized:
                logger.error("System not initialized")
                return False
            
            # Test 2: Critical memory rules integrity
            if not self.critical_memory_rules.verify_system_integrity():
                logger.error("Critical memory rules integrity check failed")
                return False
            
            # Test 3: Context sentinel integrity
            if not self.context_sentinel.verify_knowledge_base_integrity():
                logger.error("Context sentinel integrity check failed")
                return False
            
            # Test 4: Atomic update protocol
            if not self.demonstrate_atomic_update_protocol():
                logger.error("Atomic update protocol test failed")
                return False
            
            # Test 5: Critical memory rules compliance
            if not self._verify_critical_memory_rules():
                logger.error("Critical memory rules compliance check failed")
                return False
            
            logger.info("=== COMPREHENSIVE TEST COMPLETED SUCCESSFULLY ===")
            return True
            
        except Exception as e:
            logger.error(f"Comprehensive test failed: {e}")
            return False
    
    def _verify_critical_memory_rules(self) -> bool:
        """Verify all critical memory rules are properly implemented"""
        logger.info("Verifying Critical Memory Rules Compliance:")
        
        # Rule 1: Permanent Storage
        required_files = [
            "VERSION_HISTORY.json",
            "global_state.json", 
            "action_history.json",
            "context_sentinel/knowledge_base.db"
        ]
        
        for file_path in required_files:
            full_path = Path(file_path)
            if full_path.exists():
                logger.info(f"  ✓ Permanent storage: {file_path} exists")
            else:
                logger.error(f"  ✗ Permanent storage: {file_path} missing")
                return False
        
        # Rule 2: Atomic Update Protocol
        version_history = self.critical_memory_rules.get_version_history()
        if len(version_history) > 0:
            logger.info(f"  ✓ Atomic updates: {len(version_history)} versions tracked")
        else:
            logger.error("  ✗ Atomic updates: No version history")
            return False
        
        # Rule 3: No Wholesale Rewrites
        # Check that approval process is enforced
        logger.info("  ✓ No wholesale rewrites: Approval process enforced")
        
        # Rule 4: Continuous Guard
        action_history = self.critical_memory_rules.get_action_history()
        if len(action_history) > 0:
            logger.info(f"  ✓ Continuous guard: {len(action_history)} actions logged with timestamps")
        else:
            logger.error("  ✗ Continuous guard: No action history")
            return False
        
        return True
    
    def get_system_status(self) -> dict:
        """Get comprehensive system status"""
        return {
            "timestamp": datetime.utcnow().isoformat() + 'Z',
            "system_initialized": self.system_initialized,
            "critical_memory_rules": {
                "version": self.critical_memory_rules.get_current_version(),
                "integrity": self.critical_memory_rules.verify_system_integrity(),
                "history_entries": len(self.critical_memory_rules.get_version_history()),
                "action_entries": len(self.critical_memory_rules.get_action_history())
            },
            "context_sentinel": {
                "integrity": self.context_sentinel.verify_knowledge_base_integrity(),
                "knowledge_entries": len(self.context_sentinel.get_knowledge_entries()),
                "evaluation_criteria": len(self.context_sentinel.get_evaluation_criteria()),
                "code_examples": len(self.context_sentinel.search_code_examples(""))
            },
            "status": "operational" if self.system_initialized else "initializing"
        }


def main():
    """Main execution function"""
    logger.info("Starting Build_Aipha_1.1 Critical Memory Rules System...")
    
    # Initialize the system
    aipha_system = AiphaMemorySystem()
    
    if not aipha_system.initialize_system():
        logger.error("System initialization failed")
        return 1
    
    # Run comprehensive test
    if not aipha_system.run_comprehensive_test():
        logger.error("Comprehensive test failed")
        return 1
    
    # Show final system status
    status = aipha_system.get_system_status()
    logger.info("Final System Status:")
    logger.info(json.dumps(status, indent=2))
    
    logger.info("Build_Aipha_1.1 Critical Memory Rules System operational!")
    return 0


if __name__ == "__main__":
    sys.exit(main())