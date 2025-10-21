#!/usr/bin/env python3
"""
Unit tests for MigrationSteps methods
Tests comprehensive coverage of migration functionality
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
import logging
import os

from migration_steps import MigrationSteps


class TestMigrationSteps:
    """Comprehensive unit tests for MigrationSteps class"""
    
    @pytest.fixture
    def migration_steps(self):
        """Create MigrationSteps instance with mocked config"""
        with patch('migration_steps.Config') as mock_config:
            mock_config.return_value.temp_table_name = 'temp_data'
            mock_config.return_value.MYSQL_DATABASE = 'test_db'
            mock_config.return_value.UPDATE_DATE = '14/10/2025'
            mock_config.return_value.ACCESS_FILE_PATH = 'test.accdb'
            
            steps = MigrationSteps()
            return steps
    
    @pytest.fixture
    def sample_dataframe(self):
        """Create sample DataFrame with valid sample data"""
        return pd.DataFrame({
            'category': ['Category A', 'Category B', 'Category C'],
            'status': [True, False, True],
            'first_name': ['John', 'Jane', 'Bob'],
            'last_name': ['Smith', 'Doe', 'Johnson'],
            'email': ['john@example.com', 'jane@example.com', 'bob@example.com'],
            'address': ['123 Main St', '456 Oak Ave', '789 Pine Rd'],
            'phone': ['555-0123', '555-0456', '555-0789']
        })
    
    @pytest.fixture
    def mock_mysql_handler(self):
        """Create mocked MySQLHandler"""
        handler = Mock()
        handler.create_database_if_not_exists.return_value = True
        handler.connect.return_value = True
        handler.execute_query.return_value = True
        handler.get_table_count.return_value = 3
        handler.table_exists.return_value = True
        handler.connection = Mock()
        
        # Mock cursor as a simple Mock that supports context manager
        mock_cursor = MagicMock()
        handler.connection.cursor.return_value = mock_cursor
        handler.connection.commit.return_value = None
        
        handler.disconnect.return_value = None
        return handler


class TestStep1ValidateAccessFile(TestMigrationSteps):
    """Tests for step1_validate_access_file method"""
    
    def test_step1_valid_file(self, migration_steps):
        """Test validation with valid .accdb file"""
        test_file = "test_valid.accdb"
        
        with patch('os.path.exists', return_value=True):
            success, message = migration_steps.step1_validate_access_file(test_file)
            
            assert success is True
            assert "válido" in message
            assert test_file in message
    
    def test_step1_file_not_exists(self, migration_steps):
        """Test validation with non-existent file"""
        test_file = "non_existent.accdb"
        
        with patch('os.path.exists', return_value=False):
            success, message = migration_steps.step1_validate_access_file(test_file)
            
            assert success is False
            assert "no existe" in message
            assert test_file in message
    
    def test_step1_wrong_extension(self, migration_steps):
        """Test validation with wrong file extension"""
        test_file = "test.txt"
        
        with patch('os.path.exists', return_value=True):
            success, message = migration_steps.step1_validate_access_file(test_file)
            
            assert success is False
            assert ".accdb" in message


class TestStep2ExtractAccessData(TestMigrationSteps):
    """Tests for step2_extract_access_data method"""
    
    def test_step2_successful_extraction(self, migration_steps, sample_dataframe):
        """Test successful data extraction from Access"""
        test_file = "test.accdb"
        
        with patch('migration_steps.AccessReader') as mock_reader_class:
            mock_reader = Mock()
            mock_reader.read_table.return_value = sample_dataframe
            mock_reader_class.return_value = mock_reader
            
            success, df, message = migration_steps.step2_extract_access_data(test_file)
            
            assert success is True
            assert df is not None
            assert len(df) == 3
            assert "3 registros extraídos" in message
    
    def test_step2_reader_creation_failure(self, migration_steps):
        """Test failure when AccessReader creation fails"""
        test_file = "test.accdb"
        
        with patch('migration_steps.AccessReader', side_effect=Exception("Connection error")):
            success, df, message = migration_steps.step2_extract_access_data(test_file)
            
            assert success is False
            assert df is None
            assert "Error extrayendo datos de Access" in message
    
    def test_step2_empty_table(self, migration_steps):
        """Test extraction from empty table"""
        test_file = "test.accdb"
        empty_df = pd.DataFrame()
        
        with patch('migration_steps.AccessReader') as mock_reader_class:
            mock_reader = Mock()
            mock_reader.read_table.return_value = empty_df
            mock_reader_class.return_value = mock_reader
            
            success, df, message = migration_steps.step2_extract_access_data(test_file)
            
            assert success is False
            assert df is None
            assert "No se encontraron datos" in message


class TestStep3CreateTempTableAndInsert(TestMigrationSteps):
    """Tests for step3_create_temp_table_and_insert method"""
    
    def test_step3_success_basic_flow(self, migration_steps, sample_dataframe, mock_mysql_handler):
        """Test successful execution with valid DataFrame"""
        with patch('migration_steps.MySQLHandler', return_value=mock_mysql_handler):
            success, handler, message = migration_steps.step3_create_temp_table_and_insert(sample_dataframe)
            
            assert success is True
            assert handler is mock_mysql_handler
            assert "3 registros correctamente" in message
            
            # Verify MySQL operations were called
            mock_mysql_handler.create_database_if_not_exists.assert_called_once()
            mock_mysql_handler.connect.assert_called_once()
            mock_mysql_handler.get_table_count.assert_called_once()
    
    def test_step3_database_creation_failure(self, migration_steps, sample_dataframe):
        """Test failure when database creation fails"""
        mock_handler = Mock()
        mock_handler.create_database_if_not_exists.return_value = False
        
        with patch('migration_steps.MySQLHandler', return_value=mock_handler):
            success, handler, message = migration_steps.step3_create_temp_table_and_insert(sample_dataframe)
            
            assert success is False
            assert handler is None
            assert "No se pudo crear/acceder a la base de datos MySQL" in message
    
    def test_step3_missing_required_columns(self, migration_steps):
        """Test failure when DataFrame is missing required columns"""
        incomplete_df = pd.DataFrame({
            'category': ['CategoryA'],
            'status': [True]
            # Missing: first_name, last_name, email, address, phone
        })
        
        mock_handler = Mock()
        mock_handler.create_database_if_not_exists.return_value = True
        mock_handler.connect.return_value = True
        mock_handler.execute_query.side_effect = [True, True]
        
        with patch('migration_steps.MySQLHandler', return_value=mock_handler):
            success, handler, message = migration_steps.step3_create_temp_table_and_insert(incomplete_df)
            
            assert success is False
            assert handler is None
            assert "Faltan columnas en los datos del Access" in message
    
    def test_step3_empty_dataframe(self, migration_steps):
        """Test behavior with empty DataFrame"""
        empty_df = pd.DataFrame(columns=['prov', 'localidad', 'SSPA', 'nombre', 'ape1', 'ape2', 'dire', 'tlf'])
        
        mock_handler = Mock()
        mock_handler.create_database_if_not_exists.return_value = True
        mock_handler.connect.return_value = True
        mock_handler.execute_query.side_effect = [True, True]
        mock_handler.get_table_count.return_value = 0
        mock_handler.connection = Mock()
        mock_cursor = MagicMock()
        mock_handler.connection.cursor.return_value = mock_cursor
        mock_handler.connection.commit.return_value = None
        
        with patch('migration_steps.MySQLHandler', return_value=mock_handler):
            success, handler, message = migration_steps.step3_create_temp_table_and_insert(empty_df)
            
            assert success is False
            assert handler is None
            assert "No se insertaron registros" in message


class TestStep4ExecuteSQLValidations(TestMigrationSteps):
    """Tests for step4_execute_sql_validations method"""
    
    def test_step4_all_validations_pass(self, migration_steps, mock_mysql_handler):
        """Test when all SQL validations pass"""
        # Mock successful queries - return results for COUNT queries
        mock_mysql_handler.execute_query.side_effect = [
            [(1500,)],  # Initial count query
            [(1,)],     # First validation query result
            [(1,)],     # Second validation query result  
            [(1,)],     # Additional queries as needed
        ] * 10  # Repeat pattern for multiple queries
        
        success, results, message = migration_steps.step4_execute_sql_validations(mock_mysql_handler)
        
        assert success is True
        assert results is not None
        assert results['validations_passed'] is True
        assert len(results['errores']) == 0
        assert "Todas las validaciones SQL ejecutadas correctamente" in message
    
    def test_step4_exception_during_execution(self, migration_steps, mock_mysql_handler):
        """Test exception handling during SQL execution"""
        mock_mysql_handler.execute_query.side_effect = Exception("Database error")
        
        success, results, message = migration_steps.step4_execute_sql_validations(mock_mysql_handler)
        
        assert success is False
        assert results is None
        assert "Error ejecutando validaciones SQL" in message


class TestStep5RenameTables(TestMigrationSteps):
    """Tests for step5_rename_tables method"""
    
    def test_step5_successful_rename(self, migration_steps, mock_mysql_handler):
        """Test successful table renaming sequence"""
        # Mock successful SQL execution
        mock_mysql_handler.execute_query.return_value = True
        
        success, results, message = migration_steps.step5_rename_tables(mock_mysql_handler)
        
        assert success is True
        assert results is not None
        assert results['tables_renamed'] is True
        assert "Secuencia de renombrado completada exitosamente" in message
        
        # Verify the three SQL statements were executed
        assert mock_mysql_handler.execute_query.call_count == 3
    
    def test_step5_drop_table_fails(self, migration_steps, mock_mysql_handler):
        """Test failure in DROP TABLE step"""
        # Mock DROP failing
        mock_mysql_handler.execute_query.side_effect = [None, True, True]
        
        success, results, message = migration_steps.step5_rename_tables(mock_mysql_handler)
        
        assert success is False
        assert results is None
        assert "Error ejecutando DROP TABLE" in message


class TestStep6UpdateConfigDate(TestMigrationSteps):
    """Tests for step6_update_config_date method"""
    
    def test_step6_successful_update(self, migration_steps, mock_mysql_handler):
        """Test successful config date update"""
        # Mock table exists and successful update
        mock_mysql_handler.table_exists.return_value = True
        mock_mysql_handler.execute_query.side_effect = [
            True,      # UPDATE query
            [(1,)]     # ROW_COUNT query
        ]
        
        success, results, message = migration_steps.step6_update_config_date(mock_mysql_handler)
        
        assert success is True
        assert results is not None
        assert results['config_updated'] is True
        assert results['rows_affected'] == 1
        assert "Tabla config actualizada exitosamente" in message
    
    def test_step6_missing_config_table(self, migration_steps, mock_mysql_handler):
        """Test failure when config table doesn't exist"""
        mock_mysql_handler.table_exists.return_value = False
        
        success, results, message = migration_steps.step6_update_config_date(mock_mysql_handler)
        
        assert success is False
        assert results is not None
        assert results['config_updated'] is False
        assert "La tabla 'config' no existe" in message
    
    def test_step6_no_update_date_config(self, migration_steps, mock_mysql_handler):
        """Test failure when UPDATE_DATE is not configured"""
        # Mock empty UPDATE_DATE
        migration_steps.config.UPDATE_DATE = ""
        
        success, results, message = migration_steps.step6_update_config_date(mock_mysql_handler)
        
        assert success is False
        assert results is None
        assert "No se encontró UPDATE_DATE" in message
    
    def test_step6_invalid_date_format(self, migration_steps, mock_mysql_handler):
        """Test failure with invalid date format"""
        # Mock invalid date format
        migration_steps.config.UPDATE_DATE = "invalid-date"
        
        success, results, message = migration_steps.step6_update_config_date(mock_mysql_handler)
        
        assert success is False
        assert results is None
        assert "Error convirtiendo fecha" in message


class TestFullMigrationWorkflow(TestMigrationSteps):
    """Tests for run_full_migration method and complete workflow"""
    
    def test_full_migration_success(self, migration_steps, sample_dataframe):
        """Test complete successful migration workflow"""
        with patch.object(migration_steps, 'step1_validate_access_file', return_value=(True, "Success")), \
             patch.object(migration_steps, 'step2_extract_access_data', return_value=(True, sample_dataframe, "Success")), \
             patch.object(migration_steps, 'step3_create_temp_table_and_insert', return_value=(True, Mock(), "Success")), \
             patch.object(migration_steps, 'step4_execute_sql_validations', return_value=(True, {'errores': []}, "Success")), \
             patch.object(migration_steps, 'step5_rename_tables', return_value=(True, {}, "Success")), \
             patch.object(migration_steps, 'step6_update_config_date', return_value=(True, {}, "Success")):
            
            success, results = migration_steps.run_full_migration("test.accdb")
            
            assert success is True
            assert results['overall_success'] is True
            assert len(results['steps']) == 6
            assert all(step['success'] for step in results['steps'].values())
    
    def test_full_migration_step1_fails(self, migration_steps):
        """Test migration abort when step 1 fails"""
        with patch.object(migration_steps, 'step1_validate_access_file', return_value=(False, "File not found")):
            
            success, results = migration_steps.run_full_migration("test.accdb")
            
            assert success is False
            assert results['overall_success'] is False
            assert 'step1_validate_file' in results['steps']
            assert results['steps']['step1_validate_file']['success'] is False
    
    def test_full_migration_step4_fails_cascade_logic(self, migration_steps, sample_dataframe):
        """Test cascade logic when step 4 fails - should NOT execute steps 5 and 6"""
        with patch.object(migration_steps, 'step1_validate_access_file', return_value=(True, "Success")), \
             patch.object(migration_steps, 'step2_extract_access_data', return_value=(True, sample_dataframe, "Success")), \
             patch.object(migration_steps, 'step3_create_temp_table_and_insert', return_value=(True, Mock(), "Success")), \
             patch.object(migration_steps, 'step4_execute_sql_validations', return_value=(False, {'errores': ['Error 1']}, "Failed")), \
             patch.object(migration_steps, 'step5_rename_tables') as mock_step5, \
             patch.object(migration_steps, 'step6_update_config_date') as mock_step6:
            
            success, results = migration_steps.run_full_migration("test.accdb")
            
            assert success is False
            assert results['overall_success'] is False
            assert 'step4_sql_validations' in results['steps']
            assert results['steps']['step4_sql_validations']['success'] is False
            
            # Verify steps 5 and 6 were NOT called due to cascade logic
            mock_step5.assert_not_called()
            mock_step6.assert_not_called()
            
            # Verify abort reason is recorded
            assert 'abort_reason' in results
            assert "Paso 4" in results['abort_reason']


# Note: Helper function tests commented out as they reference functions
# that were specific to the original implementation and not included
# in the generic version of migration_steps.py

# class TestHelperFunctions(TestMigrationSteps):
#     """Tests for helper/convenience functions"""
#     
#     def test_test_access_file_function(self, migration_steps):
#         """Test test_access_file convenience function"""
#         from migration_steps import test_access_file
#         
#         with patch('os.path.exists', return_value=True):
#             result = test_access_file("test.accdb")
#             assert result is True
#         
#         with patch('os.path.exists', return_value=False):
#             result = test_access_file("nonexistent.accdb")
#             assert result is False
#     
#     def test_test_mysql_connection_function(self):
#         """Test test_mysql_connection convenience function"""
#         from migration_steps import test_mysql_connection
#         
#         with patch('migration_steps.MySQLHandler') as mock_handler_class:
#             mock_handler = Mock()
#             mock_handler.create_database_if_not_exists.return_value = True
#             mock_handler.connect.return_value = True
#             mock_handler_class.return_value = mock_handler
#             
#             result = test_mysql_connection()
#             assert result is True
#     
#     def test_extract_and_show_data_function(self, sample_dataframe):
#         """Test extract_and_show_data convenience function"""
#         from migration_steps import extract_and_show_data
#         
#         with patch('migration_steps.AccessReader') as mock_reader_class:
#             mock_reader = Mock()
#             mock_reader.read_table.return_value = sample_dataframe
#             mock_reader_class.return_value = mock_reader
#             
#             result = extract_and_show_data("test.accdb", limit=2)
#             assert result is not None
#             assert len(result) == 2  # Should limit to 2 rows


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])